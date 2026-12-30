"""Thí nghiệm Phase 01. Chỉ fit train fixture, chấm chuyến val tại lead 0."""

import argparse
import csv
import json
from collections import defaultdict
from datetime import timedelta
from hashlib import sha256
from math import sqrt
from pathlib import Path
from statistics import mean, median

from sklearn.tree import DecisionTreeRegressor

from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai.guards import read_json
from tv2_ai.phase01 import (KEYS, SAMPLE, fit_models, read_fixture, run_fixture,
                            training_data, vector)
from verify import rows

TARGETS = ("travel_s", "heavy_s")


def validation_trips(edges):
    trips = defaultdict(list)
    for r in rows(SAMPLE / "traversals.csv", dk.DATA_COLS):
        if r["split"] == "val":
            trips[r["pair_id"], r["route_id"]].append(r)
    for (pair, rid), trip in trips.items():
        # verify.check đã kiểm seq, chỉ chuyển hình học, mode và giờ khởi hành.
        r = trip[0]
        seq = [step["edge_id"] for step in trip]
        req = dict(schema=dk.VERSION, mode=r["mode"], as_of=r["depart_at"], reference=rid,
                   edges={k: edges[k] for k in seq}, network_version=r["network_version"],
                   routes=[dict(route_id=rid, edge_ids=seq)], feature_profile=dk.FEATURE_PROFILE)
        yield pair, req, trip


def evaluate(edges, models):
    scores = []
    for pair, req, trip in validation_trips(edges):
        for name, model in models.items():
            out = run_fixture(req, model)
            pred = next(row for row in out["results"] if row["lead_min"] == 0)
            rec = dict(pair_id=pair, route_id=pred["route_id"], mode=req["mode"],
                       depart_at=req["as_of"], model=name)
            for key in TARGETS:
                rec["true_" + key] = sum(float(r[key]) for r in trip)
                rec["pred_" + key] = pred[key]
            scores.append(rec)
    return scores


def metrics(records):
    result = {"n": len(records)}
    for key in TARGETS:
        err = [r["pred_" + key] - r["true_" + key] for r in records]
        result[key] = dict(mae=mean(map(abs, err)), rmse=sqrt(mean(e*e for e in err)),
                           bias=mean(err), max_abs=max(map(abs, err)))
    return result


def worst_trip(edges, records, models):
    worst = max(records, key=lambda r: abs(r["pred_travel_s"] - r["true_travel_s"]))
    _, req, trip = next(t for t in validation_trips(edges)
                           if (t[0], t[1]["reference"]) == (worst["pair_id"], worst["route_id"]))
    steps = [dict(edge=r["edge_id"], entered_at=r["entered_at"],
                  actual_s=[float(r[k]) for k in TARGETS]) for r in trip]
    for name, model in models.items():
        clock = dk.when(req["as_of"])
        for step in steps:
            f = dk.features(edges[step["edge"]], req["mode"], clock)
            t, h = model(f)
            step[name] = [clock.isoformat(), t, h]
            clock += timedelta(seconds=t)
    return dict(worst=worst, steps=steps)


def collisions(x, y):
    groups = defaultdict(list)
    for features, label in zip(x, y, strict=True):
        groups[features].append(label)
    conflicts = {k: v for k, v in groups.items() if len(set(v)) > 1}
    example = max(conflicts, default=None, key=lambda k: max(t for t, _ in conflicts[k])
                  - min(t for t, _ in conflicts[k]))
    return dict(unique_x=len(groups), different_labels=len(conflicts),
                affected_rows=sum(map(len, conflicts.values())),
                example_x=example, example_y=conflicts.get(example, []))


def ranges(x, observations):
    result = {}
    for i, key in enumerate(KEYS):
        train = [r[i] for r in x]
        values = [r[i] for r in observations]
        lo, hi = min(train), max(train)
        result[key] = dict(train=[lo, median(train), hi],
                           observed=[min(values), median(values), max(values)],
                           outside=sum(v < lo or v > hi for v in values), n=len(values))
    return result


def segment_trials(raw, models, x, y):
    # Đối chứng duy nhất thay y/m thành y, cùng X và cấu hình cây.
    direct = DecisionTreeRegressor(max_depth=6, min_samples_leaf=20, random_state=120).fit(x, y)

    def control(f):
        return direct.predict([vector(f)])[0]

    trials, coverage, paired = [], {}, defaultdict(dict)
    for limit in (100, 250, 500):
        req = build_request(raw, max_segment_m=limit)
        lengths = [e["length_m"] for e in req["edges"].values()]
        captured = defaultdict(list)
        for start in ("16:45", "16:59", "07:59"):
            for mode in dk.MODES:
                dep = raw["as_of"][:11] + start + ":00+07:00"
                req = build_request(raw, mode=mode, as_of=dep, max_segment_m=limit)
                routes = {r["route_id"]: r["edge_ids"] for r in req["routes"]}
                for name, model in {**models, "direct_seconds_control": control}.items():
                    def trace(f):
                        if start == "16:45" and name in models:
                            captured[name].append(vector(f))
                        return model(f)

                    for row in run_fixture(req, trace)["results"]:
                        rid = row["route_id"]
                        rec = dict(cap_m=limit, mode=mode, model=name, route=rid,
                                   segments=len(routes[rid]), depart=row["depart_at"],
                                   length_m=row["length_m"], travel_s=row["travel_s"],
                                   heavy_s=row["heavy_s"])
                        paired[name, mode, rid, row["depart_at"]][limit] = rec
                        trials.append(rec)
        coverage[limit] = dict(range_as_of=raw["as_of"], n=len(lengths), length_m=[min(lengths), median(lengths), max(lengths)],
                               ranges={k: ranges(x, v) for k, v in captured.items()})
    summaries = {}
    def spread(p):
        ts = [r["travel_s"] for r in p.values()]
        return 100 * (max(ts) - min(ts)) / p[500]["travel_s"]

    for name in (*models, "direct_seconds_control"):
        pairs = [v for k, v in paired.items() if k[0] == name]
        if any(len(p) != 3 or len({r["length_m"] for r in p.values()}) != 1 for p in pairs):
            raise ValueError("Không cùng chiều dài hoặc thiếu cấu hình so sánh")
        worst = max(pairs, key=spread)
        summaries[name] = dict(n=len(pairs), max_spread_pct=spread(worst),
                               median_spread_pct=median(map(spread, pairs)), worst=worst)
    return trials, coverage, summaries


def isolate(raw, models):
    """Thử nghiệm chẩn đoán trên hai ca lệch nhất, không thay đổi rollout thật."""
    result = {}
    for name, rid, start in (("tree", "R1", "16:59"), ("B0", "R0", "07:59")):
        result[name] = {}
        for limit in (100, 250, 500):
            dep = dk.when(raw["as_of"][:11] + start + ":00+07:00")
            req = build_request(raw, mode="motorcycle", max_segment_m=limit)
            route = next(r for r in req["routes"] if r["route_id"] == rid)
            table = {}
            for variant in ("normal", "fixed_clock", "fixed_midpoint", "both_fixed"):
                clock, total = dep, 0.0
                for eid in route["edge_ids"]:
                    e = req["edges"][eid]
                    if variant in ("fixed_midpoint", "both_fixed"):
                        e = dict(e, mid_lat=10.802, mid_lon=106.683)
                    when = dep if variant in ("fixed_clock", "both_fixed") else clock
                    t, _ = models[name](dk.features(e, req["mode"], when))
                    total += t
                    clock += timedelta(seconds=t)
                table[variant] = round(total, 3)
            result[name][limit] = table
    return result


def sensitivity(raw, models):
    # Một điểm và giờ cố định, chỉ thay chiều dài. Sau đó chỉ đổi giờ hoặc xe.
    edge = next(iter(build_request(raw)["edges"].values()))
    output = {}
    for name, model in models.items():
        length_rates = {}
        for length in (1, 100, 500, 526, 606, 743, 850, 1000, 5000):
            f = dk.features(dict(edge, length_m=length), "motorcycle", "2026-12-21T07:30:00+07:00")
            length_rates[length] = [v/length for v in model(f)]
        by_time = {}
        for hour in ("07:30", "11:00", "16:45", "17:30", "23:00"):
            by_time[hour] = {}
            for mode in dk.MODES:
                req = build_request(raw, mode=mode, as_of=f"2026-12-21T{hour}:00+07:00")
                first = run_fixture(req, model)["results"][0]
                by_time[hour][mode] = [first[k] for k in TARGETS]
        output[name] = dict(rate_s_per_m=length_rates, R0_by_time=by_time)
    return output


def audit(outdir):
    edges, train = read_fixture()
    x, y = training_data(edges, train)
    models = fit_models(x, y)
    records = evaluate(edges, models)
    if records != evaluate(edges, fit_models(x, y)):
        raise ValueError("Fit lặp lại cho dự báo khác")
    val = {}
    for name in models:
        subset = [r for r in records if r["model"] == name]
        val[name] = {"all": metrics(subset)}
        for mode in dk.MODES:
            val[name][mode] = metrics([r for r in subset if r["mode"] == mode])
    raw = read_json(SAMPLE / "route_geometry_fixture.json")
    trials, stats, spreads = segment_trials(raw, models, x, y)
    times = {}
    for hour in ("06:00", "12:00", "23:00"):
        first = next(iter(build_request(raw)["edges"].values()))
        f = dk.features(first, "motorcycle", f"2026-12-21T{hour}:00+07:00")
        times[hour] = {k: r for k, r in ranges(x, [vector(f)]).items() if k.startswith("time_")}
    report = dict(clock_checks=times, scope="PASS_CONTRACT_ONLY", fit_rows=len(x), keys=KEYS,
                  xy_sha256=sha256(json.dumps([x, y]).encode()).hexdigest(),
                  train_unique_edges=len({r["edge_id"] for r in train}),
                  train_collisions=collisions(x, y), validation=val, repeated_fit_equal=True,
                  worst_trip=worst_trip(edges, records, models), geometry=stats,
                  spread=spreads, controls=isolate(raw, models), sensitivity=sensitivity(raw, models))
    outdir.mkdir(exist_ok=True, parents=True)
    for name, data in [("validation", records), ("segmentation", trials)]:
        with (outdir / (name + ".csv")).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    (outdir / "analysis.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("PASS_CONTRACT_ONLY", len(records), "val predictions,", len(trials), "segmentation rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("tv2_ai/evidence/deep"))
    audit(parser.parse_args().out)
