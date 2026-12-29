"""Development-only reader. Never opens traversals.csv or fits a transform."""
from collections import Counter
import csv
from datetime import timedelta
from hashlib import sha256
from math import isfinite

import numpy as np

from shared import contract as dk
from tv2_ai.guards import read_json, timestamp
from tv2_ai.predictor import ORDER, vector


def read_rows(file, columns):
    with file.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns:
            raise ValueError("Unexpected CSV schema")
        yield from reader


def check_groups(records, windows):
    runs, pairs, dates = {}, {}, {}
    for row in records:
        split, run, pair = row["split"], row["run_id"], row["pair_id"]
        day = row["depart_at"][:10]
        if split not in ("train", "val", "cal") or not run or not pair or day not in windows[split]:
            raise ValueError("Outside development splits")
        if (runs.setdefault(run, split) != split or dates.setdefault(day, split) != split
                or pairs.setdefault(pair, (split, run, row["mode"], row["depart_at"])) !=
                (split, run, row["mode"], row["depart_at"])):
            raise ValueError("Leaking run, date or pair")
        yield row


def load_data(root):
    m = read_json(root / "manifest.json")
    if (m["schema"] != dk.VERSION or m["feature_profile"] != dk.FEATURE_PROFILE
            or m["feature_order"] != list(ORDER) or m["network_version"] != "a20-synthetic-10-v1"
            or m["fixture"] is not False or m["source"] != "synthetic"
            or m["simulator_version"] != "demo-flow-1"):
        raise ValueError("Expected demo-flow-1 development release")
    for name in ("edges.csv", "development.csv"):
        if sha256((root / name).read_bytes()).hexdigest() != m["sha256"][name]:
            raise ValueError("Development file changed: " + name)
    edges = {e["edge_id"]: e for e in read_rows(root/"edges.csv", dk.EDGE_COLS)}
    windows = m["time_windows"]
    dates = [day for s in dk.SPLITS for day in windows[s]]
    if dates != sorted(set(dates)):
        raise ValueError("Overlapping split windows")
    parts = {s: ([], [], []) for s in ("train", "val")}
    seen, counts = set(), Counter()
    prev = None
    for row in check_groups(read_rows(root / "development.csv", dk.DATA_COLS), windows):
        split = row["split"]
        counts[split] += 1
        if split == "cal":
            continue
        edge = edges[row["edge_id"]]
        if edge["area"] != "A" or edge["network_version"] != m["network_version"] or row["network_version"] != m["network_version"]:
            raise ValueError("Foreign network")
        group = (row["pair_id"], row["route_id"])
        if group != prev:
            if group in seen:
                raise ValueError("Reused trip")
            prev, entry, seq = group, timestamp(row["depart_at"]), 0
            seen.add(group)
        if int(row["seq"]) != seq or timestamp(row["entered_at"]) != entry:
            raise ValueError("Broken traversal")
        f = dk.features(edge, row["mode"], entry, profile=dk.FEATURE_PROFILE)
        t, h = float(row["travel_s"]), float(row["heavy_s"])
        if not (isfinite(t) and t > 0 and 0 <= h <= t):
            raise ValueError("Invalid target")
        x, y, info = parts[split]
        x.append(vector(f))
        y.append((t, h))
        info.append((row["pair_id"], row["mode"], row["depart_at"], edge["edge_id"]))
        entry += timedelta(seconds=t)
        if str(entry.date()) != row["depart_at"][:10]:
            raise ValueError("Target crosses date boundary")
        seq += 1
    if any(counts[s] != m["counts"]["by_split"][s] or not counts[s] for s in ("train", "val", "cal")):
        raise ValueError("Missing split rows")
    return m, edges, {s: (np.asarray(x), np.asarray(y), info) for s, (x, y, info) in parts.items()}
