"""Structural QA on all splits (TV1). Label summaries and replay on development only."""
import argparse
from collections import Counter
import csv
from datetime import timedelta
import json
import math
from pathlib import Path
from statistics import fmean, quantiles

from shared import contract as dk
from tv1_data.demo_release import DEFAULT, DEV, make_network
from tv1_data.generate import digest, simulate, save_json
from tv1_data.qa import read_csv, require
from verify import check


def summary(values):
    q = quantiles(values, n=100, method="inclusive")
    return dict(n=len(values), min=min(values), median=q[49], p95=q[94],
                mean=round(fmean(values), 6), max=max(values), zero_pct=round(100*values.count(0)/len(values), 4))


def ranges(edges):
    return {k: summary([float(e[k]) for e in edges]) for k in ("length_m", "mid_lat", "mid_lon")}


def audit(folder):
    if not __debug__:
        raise ValueError("verify.py requires assertions")
    check(folder)  # TV1 only: structural constraints including split isolation, no holdout metrics
    m = json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    for name, sha in m["sha256"].items():
        require(digest(folder/name) == sha, "Hash mismatch: " + name)
    cfg = m["config"]
    edges, paths, hashes = make_network(cfg)
    require(hashes == m["geometry_sha256"], "Geometry drift")
    a, b = [[e for e in edges.values() if e["area"] == area] for area in "AB"]
    require(max(e["mid_lon"] for e in a) < min(e["mid_lon"] for e in b), "Area overlap")
    require(read_csv(folder/"edges.csv") == [
        {k: str(v) if v is not None else "" for k, v in e.items()} for e in edges.values()
    ], "Edge export mismatch")
    dates = [d for s in dk.SPLITS for d in m["time_windows"][s]]
    require(dates == sorted(set(dates)), "Overlapping dates")
    counts, trips, modes = Counter(), Counter(), Counter()
    with (folder/"traversals.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            s = row["split"]
            require(row["depart_at"][:10] in m["time_windows"][s], "Wrong day")
            counts[s] += 1
            modes[row["mode"]] += 1
            trips[s] += int(row["seq"] == "0")
    require(counts == m["counts"]["by_split"] and trips == m["counts"]["trips"]
            and modes == m["counts"]["by_mode"], "Bad counts")
    stats = {s: dict(hours=Counter(), modes=Counter(), travel_s=[], heavy_s=[]) for s in DEV}
    seen, used = set(), set()
    expected = None
    sim = dict(cfg, stress_load=cfg["extra_load"])
    with (folder/"development.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            require(all(r.values()) and r["split"] in DEV, "Missing field or wrong split")
            key = (r["pair_id"], r["route_id"], r["seq"])
            require(key not in seen, "Duplicate")
            seen.add(key)
            eid, mode, entry = r["edge_id"], r["mode"], dk.when(r["entered_at"])
            edge = edges[eid]
            require(edge["area"] == "A" and paths[r["pair_id"].split(":")[-1]][int(r["seq"])] == eid,
                    "Topology mismatch")
            require(entry == (expected if int(r["seq"]) else dk.when(r["depart_at"])), "Broken chain")
            t, h = simulate(edge, mode, entry, m["seed"], sim, stress=True)
            require((t, h) == (float(r["travel_s"]), float(r["heavy_s"])), "Replay mismatch")
            expected = entry + timedelta(seconds=t)
            if r["split"] == "train":
                used.add(eid)
            feat = dk.features(edge, mode, entry)
            bare = {k: v for k, v in edge.items() if k not in dk.OPTIONAL_KEYS}
            require(tuple(feat) == dk.feature_keys() and all(map(math.isfinite, feat.values()))
                    and feat == dk.features(bare, mode, entry), "Core drift")
            group = stats[r["split"]]
            group["hours"][entry.hour] += 1
            group["modes"][mode] += 1
            group["travel_s"].append(t)
            group["heavy_s"].append(h)
    for s, group in stats.items():
        require(len(group["travel_s"]) == counts[s], "Wrong development size")
        for name in ("travel_s", "heavy_s"):
            group[name] = summary(group[name])
        require(group["heavy_s"]["zero_pct"] < 99, "Degenerate heavy target")
    return dict(counts=m["counts"], development=stats, dev_duplicates=0, dev_required_missing=0,
                optional=dk.optional_coverage(a), masked_rows=len(seen), demo=ranges(a),
                train=ranges([edges[k] for k in sorted(used)]), test_area_longitude_min=min(e["mid_lon"] for e in b))


def sensitivity(folder, replay, alternate, loaded):
    def hashes(root):
        m = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
        for name, sha in m["sha256"].items():
            require(digest(root/name) == sha, "Hash mismatch")
        return m["sha256"]
    ref = hashes(folder)
    require(ref == hashes(replay), "Not reproducible")
    result = {}
    for tag, root in (("seed120", folder), ("seed121", alternate), ("load015", loaded)):
        sha = hashes(root)
        require(sha["edges.csv"] == ref["edges.csv"], "Geometry changed")
        if root != folder:
            require(sha["development.csv"] != ref["development.csv"], "No variation")
        with (root/"development.csv").open(encoding="utf-8") as f:
            labels = [(float(r["travel_s"]), float(r["heavy_s"])) for r in csv.DictReader(f)
                      if r["split"] == "train"]
        result[tag] = dict(sha=sha["development.csv"], travel_s=summary([t for t, _ in labels]),
                           heavy_s=summary([h for _, h in labels]))
    return dict(replay_exact=True, train=result)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path, nargs="?", default=DEFAULT)
    ap.add_argument("--sensitivity", type=Path, nargs=3, metavar=("REPLAY", "ALT", "LOADED"))
    args = ap.parse_args()
    result = sensitivity(args.folder, *args.sensitivity) if args.sensitivity else audit(args.folder)
    save_json(args.folder / ("sensitivity.json" if args.sensitivity else "qa.json"), result)
    print(json.dumps(result, indent=2))
