"""TV1-only writer. Never give traversals.csv to the model pipeline."""
import argparse
import csv
from collections import Counter
from contextlib import nullcontext
from datetime import timedelta
import json
from pathlib import Path

from shared import contract as dk
from shared.route_adapter import build_request
from tv1_data.generate import HERE, digest, save_json, simulate, write_csv

CATALOG = HERE.parent / "sample/generated_10"
DEFAULT = HERE / "demo_release"
DEV = ("train", "val", "cal")


def make_network(cfg):
    """Prefix segment keys because every file calls its sole route R0."""
    edges, paths, sources = {}, {}, {}
    for i in range(1, 14):
        if i <= 10:
            key = f"S{i:02}"
            file = CATALOG / f"{key}.json"
            raw = json.loads(file.read_text(encoding="utf-8-sig"))
            sources[file.name] = digest(file)
            if (raw["demo_metadata"]["scenario_id"] != key or raw["source_kind"] != "fixture"
                    or raw["network_version"] != cfg["network_version"]):
                raise ValueError("Wrong geometry")
            area = "A"
        else:
            # A separate artificial zig-zag network, disjoint longitude and different shapes.
            key, area = f"B{i-10}", "B"
            coords = [[107.05 + j * .0024, 10.75 + (i-11)*.02 + (j % 3)*.0005*i/10]
                      for j in range(10 + i-11)]
            raw = dict(schema=dk.VERSION, source_kind="fixture", network_version=cfg["network_version"],
                       as_of="2026-01-05T00:00:00+07:00", reference="R0",
                       routes=[dict(route_id="R0", allowed_modes=list(dk.MODES),
                                    geometry=dict(type="LineString", coordinates=coords))])
        req, other = [build_request(raw, mode=m) for m in dk.MODES]
        if len(req["routes"]) != 1 or req["edges"] != other["edges"]:
            raise ValueError("Expected one common geometry")
        paths[key] = []
        for eid in req["routes"][0]["edge_ids"]:
            uid = key + ":" + eid
            edges[uid] = dict(req["edges"][eid], area=area, edge_id=uid)
            paths[key].append(uid)
    return edges, paths, sources


def generate(folder=DEFAULT, seed=120, extra_load=0.0, *, development_only=False):
    cfg = json.loads((HERE / "demo_config.json").read_text(encoding="utf-8"))
    if not 0 <= extra_load <= 1:
        raise ValueError("extra-load outside [0,1]")
    cfg["extra_load"] = extra_load
    edges, paths, sources = make_network(cfg)
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    if development_only and any(folder.iterdir()):
        raise ValueError("Use an empty directory for a development-only run")
    if (folder / "manifest.json").exists():
        old = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if old.get("simulator_version") != cfg["simulator_version"]:
            raise ValueError("Use a separate demo release directory")
    save_json(folder / "config.json", cfg)
    write_csv(folder / "edges.csv", dk.EDGE_COLS, edges.values())
    save_json(folder / "topology.json", paths)
    day = dk.when(cfg["start_date"] + "T00:00:00+07:00")
    windows, counts, vehicles, trips = {}, Counter(), Counter(), Counter()
    full_output = (nullcontext() if development_only else
                   (folder / "traversals.csv").open("w", newline="", encoding="utf-8"))
    with full_output as all_out, (
            folder / "development.csv").open("w", newline="", encoding="utf-8") as dev_out:
        dev_csv = csv.writer(dev_out, lineterminator="\n")
        dev_csv.writerow(dk.DATA_COLS)
        if all_out is not None:
            all_csv = csv.writer(all_out, lineterminator="\n")
            all_csv.writerow(dk.DATA_COLS)
        for split in dk.SPLITS:
            windows[split] = []
            sim = dict(cfg, stress_load=extra_load + (cfg["stress_load"] if split == "stress" else 0))
            for _ in range(cfg["days"][split]):
                windows[split].append(str(day.date()))
                if development_only and split not in DEV:
                    # Keep the calendar for split checks without generating held-out labels.
                    day += timedelta(days=1)
                    continue
                run = f"{seed}:{day.date()}"
                for minute in cfg["departure_minutes"]:
                    dep = day + timedelta(minutes=minute)
                    for mode in dk.MODES:
                        for sid, seq in paths.items():
                            if sid.startswith("B") != (split == "test_area"):
                                continue
                            pair = f"{run}:{minute}:{mode}:{sid}"
                            trips[split] += 1
                            entry = dep
                            for idx, eid in enumerate(seq):
                                t, h = simulate(edges[eid], mode, entry, seed, sim, stress=True)
                                if not (0 < t < 86400 and 0 <= h <= t):
                                    raise ValueError("Invalid traversal duration")
                                row = [cfg["network_version"], run, split, pair, mode, dep.isoformat(),
                                       "R0", idx, eid, entry.isoformat(), t, h]
                                if all_out is not None:
                                    all_csv.writerow(row)
                                if split in DEV:
                                    dev_csv.writerow(row)
                                counts[split] += 1
                                vehicles[mode] += 1
                                entry += timedelta(seconds=t)
                            if entry.date() != day.date():
                                raise ValueError("Split boundary crossed")
                day += timedelta(days=1)
    names = ["config.json", "edges.csv", "development.csv", "topology.json"]
    if not development_only:
        names.append("traversals.csv")
    manifest = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE, feature_order=dk.feature_keys(),
                    source="synthetic", fixture=False, seed=seed, network_version=cfg["network_version"],
                    simulator_version=cfg["simulator_version"], time_windows=windows, config=cfg,
                    geometry_source="sample/generated_10/S01..S10 algorithmic fixtures A; separate zig-zags B",
                    geometry_sha256=sources, navigation_safe=False,
                    assumptions="Shared area/day load and wave, local edge noise, weekday peaks 07:30/17:30, "
                                "weekend peak x0.8. Extra load added before clipping. Synthetic only.",
                    labels="Seconds integrated per speed bin. heavy_s counts time at speed <= heavy_threshold_kmh.",
                    counts=dict(edges=len(edges), trips=trips, by_split=counts, by_mode=vehicles,
                                traversals=sum(counts.values()), days=cfg["days"]),
                    holdouts="Only TV1 holds traversals.csv. AI reads development.csv only.",
                    sha256={name: digest(folder / name) for name in names})
    if development_only:
        manifest["holdouts"] = "Development only. Reserved dates skipped before simulation."
        manifest["counts"]["days"] = {k: cfg["days"][k] for k in DEV}
    save_json(folder / "manifest.json", manifest)
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT)
    ap.add_argument("--seed", type=int, default=120)
    ap.add_argument("--extra-load", type=float, default=0.)
    ap.add_argument("--development-only", action="store_true",
                    help="Only simulate train, val, cal in an empty directory")
    args = ap.parse_args()
    m = generate(args.out, args.seed, args.extra_load, development_only=args.development_only)
    print(json.dumps([m["counts"], m["sha256"]], indent=2))
