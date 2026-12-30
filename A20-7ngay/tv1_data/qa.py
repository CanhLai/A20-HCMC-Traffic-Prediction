"""Dataset QA beyond the frozen shared verifier; fails with a nonzero exit."""
import argparse
import copy
import csv
import json
import math
from collections import Counter
from pathlib import Path

from shared.contract import CLASSES, feature_keys, features, optional_coverage, when
from tv1_data.generate import digest, save_json, simulate
from verify import check


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def audit(folder):
    folder = Path(folder)
    check(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    edges = {e["edge_id"]: e for e in read_csv(folder / "edges.csv")}
    rows = read_csv(folder / "traversals.csv")
    topo = json.loads((folder / "topology.json").read_text(encoding="utf-8"))
    for name, expected in manifest["sha256"].items():
        require(digest(folder / name) == expected, f"Hash mismatch: {name}")
    require(manifest["feature_order"] == list(feature_keys()), "Feature order mismatch")
    require(manifest["counts"]["edges"] == len(edges), "Edge count mismatch")
    require(manifest["counts"]["traversals"] == len(rows), "Traversal count mismatch")
    require(manifest["counts"]["pairs"] == len({r["pair_id"] for r in rows}), "Pair count mismatch")
    require(manifest["counts"]["by_split"] == dict(Counter(r["split"] for r in rows)), "Split counts mismatch")
    require(manifest["counts"]["by_mode"] == dict(Counter(r["mode"] for r in rows)), "Mode counts mismatch")
    for edge in edges.values():
        require(edge["road_class"] in CLASSES, "Unknown road class spelling")
        require(0 < float(edge["length_m"]) <= 500, "Invalid segment length")
    seen, states, dates, mode_counts = set(), {}, {}, Counter()
    previous = None
    for row in rows:
        key = (row["pair_id"], row["route_id"], row["seq"])
        require(key not in seen, "Duplicate traversal key")
        seen.add(key)
        edge = edges[row["edge_id"]]
        entry, dep = when(row["entered_at"]), when(row["depart_at"])
        require(entry.date() == dep.date(), "Cross-day entry")
        require(dep.date().isoformat() in manifest["time_windows"][row["split"]], "Date outside split window")
        require(dates.setdefault(dep.date(), row["split"]) == row["split"], "Day leakage across splits")
        mode_counts[(row["split"], row["mode"])] += 1
        f = features(edge, row["mode"], entry)
        masked = copy.deepcopy(edge)
        for name in ("lanes", "maxspeed_kmh", "road_class"):
            masked.pop(name, None)
        require(tuple(f) == feature_keys() and f == features(masked, row["mode"], entry), "Optional tags affect core")
        require(all(math.isfinite(v) for v in f.values()), "Nonfinite core feature")
        travel, heavy = simulate(edge, row["mode"], entry, manifest["seed"], manifest["config"], row["split"] == "stress")
        require(abs(travel - float(row["travel_s"])) < 1e-5 and abs(heavy - float(row["heavy_s"])) < 1e-5, "Label replay mismatch")
        # Two alternative routes reaching the same edge at the same instant share labels.
        state_key = (row["run_id"], row["mode"], row["edge_id"], row["entered_at"])
        labels = (row["travel_s"], row["heavy_s"])
        require(states.setdefault(state_key, labels) == labels, "Route-dependent traffic state")
        route_key = (row["pair_id"], row["route_id"])
        if previous and previous[0] == route_key:
            require(topo["edges"][previous[1]]["end"] == topo["edges"][row["edge_id"]]["start"], "Disconnected route")
        previous = (route_key, row["edge_id"])
    for split in manifest["time_windows"]:
        require(all(mode_counts[(split, mode)] for mode in ("motorcycle", "passenger")), "Missing mode in split")
    development = read_csv(folder / "development.csv")
    require(development == [r for r in rows if r["split"] in ("train", "val", "cal")], "Development export contains wrong labels")
    status = "PASS_SYNTHETIC_RELEASE" if manifest.get("size") == "full" else "PASS_SYNTHETIC_PILOT"
    return dict(status=status, counts=manifest["counts"],
                optional_coverage=optional_coverage(edges), feature_order=list(feature_keys()),
                checks=["shared verifier", "file hashes", "counts", "connected directed routes",
                        "disjoint dates/runs/pairs", "held-out B edges", "label replay", "shared traffic state",
                        "both modes per split", "optional masking", "development excludes holdouts"],
                limitation="No real-route or real-world accuracy evidence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(args.folder)
    if args.out:
        save_json(args.out, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
