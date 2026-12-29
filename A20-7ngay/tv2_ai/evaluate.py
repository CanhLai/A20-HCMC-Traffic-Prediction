"""Matched validation, edge-level and autoregressive trip-level, no holdout access."""
import argparse
from collections import defaultdict
from itertools import groupby
import json
from pathlib import Path

import numpy as np

from shared import contract as dk
from tv2_ai.development import load_data
from tv2_ai.guards import read_json
from tv2_ai.phase01 import hour_of_day
from tv2_ai.predictor import ARTIFACTS, ORDER, estimate, load_model


def fit_b0(x, y):
    totals = defaultdict(lambda: np.zeros(3))
    for row, (t, h) in zip(x, y, strict=True):
        f = dict(zip(ORDER, row, strict=True))
        totals[int(f["motorcycle"]), hour_of_day(f)] += (f["length_m"], t, h)
    if len(totals) != 48:
        raise ValueError("Need both modes and 24 hours")
    return {key: (t / length, h / length) for key, (length, t, h) in totals.items()}


def metrics(y, predictions):
    err = np.asarray(predictions) - np.asarray(y)
    if err.shape != (len(y), 2) or not np.isfinite(err).all():
        raise ValueError("Non-finite predictions or unmatched keys")
    return dict(n=len(y), **{label: dict(mae=round(float(np.mean(abs(col))), 5),
                                         rmse=round(float(np.sqrt(np.mean(col**2))), 5))
                            for col, label in zip(err.T, ("travel_s", "heavy_s"))})


def evaluate(edges, parts, nodes):
    x, y, info = parts["val"]
    b0 = fit_b0(*parts["train"][:2])

    def baseline(f):
        t, h = b0[f["motorcycle"], hour_of_day(f)]
        return t * f["length_m"], h * f["length_m"]

    methods = {"B0": baseline, "tree": lambda f: estimate(nodes, f)}
    predictions = {name: [] for name in methods}
    groups = defaultdict(list)
    for i, (row, (_, mode, _, eid)) in enumerate(zip(x, info, strict=True)):
        f = dict(zip(ORDER, row, strict=True))
        length, hour = f["length_m"], hour_of_day(f)
        slot = "06-08" if 6 <= hour < 9 else "16-18" if 16 <= hour < 19 else "other"
        bucket = "<150" if length < 150 else "150-299" if length < 300 else ">=300"
        for key in (mode, "hour:"+slot, "metres:"+bucket, eid.split(":")[0], "all_optional_missing"):
            groups[key].append(i)
        for name, fn in methods.items():
            predictions[name].append(fn(f))

    def compare(truth, preds):
        return {name: metrics(truth, values) for name, values in preds.items()}

    pred = {name: np.array(values) for name, values in predictions.items()}
    report = dict(edge=compare(y, pred), groups={
        k: compare(y[idx], {m: v[idx] for m, v in pred.items()}) for k, idx in sorted(groups.items())
    })
    # Each trip has one observed simulated departure. Score only its matching +0.
    truth, trips = [], {name: [] for name in methods}
    for _, rows in groupby(range(len(info)), key=lambda i: info[i][0]):
        idx = list(rows)
        _, mode, dep, _ = info[idx[0]]
        ids = [info[i][3] for i in idx]
        req = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE, as_of=dep, mode=mode,
                   reference="R0", edges=edges, routes=[dict(route_id="R0", edge_ids=ids)])
        truth.append(y[idx].sum(axis=0))
        for name, fn in methods.items():
            out = dk.rollout(req, fn)["results"][0]
            trips[name].append([out["travel_s"], out["heavy_s"]])
    report["trip"] = compare(truth, trips)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, required=True)
    m, edges, parts = load_data(ap.parse_args().data)
    meta = read_json(ARTIFACTS / "metadata.json")
    if m["sha256"]["development.csv"] != meta["development_sha256"]:
        raise ValueError("Different development release")
    results = evaluate(edges, parts, load_model())
    if results != meta["validation"]:
        raise ValueError("Metrics do not reproduce")
    print(json.dumps(results, indent=2))
