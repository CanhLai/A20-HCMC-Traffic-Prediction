"""Phase 03 calibration feasibility audit strictly on the ``cal`` split inside development.csv.

This module NEVER opens ``traversals.csv`` or any holdout split. It evaluates
two split-conformal ETA interval candidates using Leave-One-Day-Out (LODO)
cross-validation across the 7 calendar days of ``cal`` and records whether ETA
intervals should remain ``null`` pending independent holdout verification.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import timedelta
from hashlib import sha256
import json
from math import ceil, isfinite
from pathlib import Path
import sys

import numpy as np

from shared import contract as dk
from tv2_ai.development import check_groups, read_rows
from tv2_ai.evaluate import fit_b0
from tv2_ai.guards import timestamp
from tv2_ai.phase03_evaluate import (
    _compare_pair,
    _collect_losses,
    _drift_against_val,
    _time_slot,
    _top_failures,
    _write_json,
    check_development,
    read_control,
    deserialize_b0,
    make_b0_fn,
    make_tree_fn,
    verify_lock_against_artifacts,
)
from tv2_ai.predictor import ARTIFACTS, ORDER, vector
from itertools import groupby


def load_dev_with_cal(root: Path):
    """Load train, val, and cal strictly from development.csv with group/hash checks."""
    root = Path(root)
    m = check_development(root)
    for name in ("edges.csv", "development.csv"):
        if sha256((root / name).read_bytes()).hexdigest() != m["sha256"][name]:
            raise ValueError(f"Development file changed: {name}")
    edges = {e["edge_id"]: e for e in read_rows(root / "edges.csv", dk.EDGE_COLS)}
    windows = m["time_windows"]
    dates = [day for s in dk.SPLITS for day in windows[s]]
    if dates != sorted(set(dates)):
        raise ValueError("Overlapping split windows")

    parts = {s: ([], [], []) for s in ("train", "val", "cal")}
    seen = set()
    prev = None
    for row in check_groups(read_rows(root / "development.csv", dk.DATA_COLS), windows):
        split = row["split"]
        edge = edges[row["edge_id"]]
        if (
            edge["area"] != "A"
            or edge["network_version"] != m["network_version"]
            or row["network_version"] != m["network_version"]
        ):
            raise ValueError("Foreign network")
        if row["route_id"] != "R0":
            raise ValueError("Expected a single R0 per pair for this release")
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

    for split in ("train", "val", "cal"):
        if len(parts[split][0]) != m["counts"]["by_split"][split] or not parts[split][0]:
            raise ValueError(f"Missing rows in split: {split}")

    return (
        m,
        edges,
        {s: (np.asarray(x), np.asarray(y), info) for s, (x, y, info) in parts.items()},
    )


def _conformal_quantile(scores: np.ndarray, alpha: float) -> float:
    n = len(scores)
    if scores.ndim != 1 or not 0 < alpha < 1 or not np.isfinite(scores).all() or (scores < 0).any():
        raise ValueError("Invalid conformal scores or alpha")
    k = ceil((n + 1) * (1.0 - alpha))
    if not 1 <= k <= n:
        raise ValueError("Too few calibration scores for a finite interval")
    return float(np.sort(scores)[k - 1])


def _residual_stats(values: np.ndarray) -> dict:
    return {
        "n": int(len(values)),
        "mean": round(float(np.mean(values)), 5),
        "p50": round(float(np.quantile(values, 0.50)), 5),
        "p80": round(float(np.quantile(values, 0.80)), 5),
        "p90": round(float(np.quantile(values, 0.90)), 5),
        "p95": round(float(np.quantile(values, 0.95)), 5),
        "max": round(float(np.max(values)), 5),
    }


def _collect_trip_predictions(edges: dict, part: tuple, tree_fn, b0_fn) -> list[dict]:
    _x, y, info = part
    records = []
    for pair_id, rows in groupby(range(len(info)), key=lambda i: info[i][0]):
        idx = list(rows)
        _, mode, dep, first_eid = info[idx[0]]
        dep_dt = timestamp(dep)
        ids = [info[i][3] for i in idx]
        req = {
            "schema": dk.VERSION,
            "feature_profile": dk.FEATURE_PROFILE,
            "as_of": dep,
            "mode": mode,
            "reference": "R0",
            "edges": edges,
            "routes": [{"route_id": "R0", "edge_ids": ids}],
        }
        true_t, true_h = float(y[idx, 0].sum()), float(y[idx, 1].sum())
        out_tr = dk.rollout(req, tree_fn)["results"][0]
        out_b0 = dk.rollout(req, b0_fn)["results"][0]
        slot, regime = _time_slot(dep_dt.hour)
        day_type = "day_type:weekend" if dep_dt.weekday() >= 5 else "day_type:weekday"
        scenario = first_eid.split(":")[0]
        pred_t, pred_h = float(out_tr["travel_s"]), float(out_tr["heavy_s"])
        b0_t, b0_h = float(out_b0["travel_s"]), float(out_b0["heavy_s"])
        records.append(
            {
                "pair_id": pair_id,
                "day": str(dep_dt.date()),
                "depart_at": dep,
                "mode": mode,
                "scenario": scenario,
                "slot": slot,
                "regime": regime.split(":")[1],
                "day_type": day_type.split(":")[1],
                "length_m": round(float(out_tr["length_m"]), 3),
                "true_travel_s": true_t,
                "pred_tree_travel_s": pred_t,
                "pred_b0_travel_s": b0_t,
                "abs_err_travel_s": round(abs(pred_t - true_t), 3),
                "signed_err_travel_s": pred_t - true_t,
                "rel_abs_err_travel_s": abs(pred_t - true_t) / pred_t,
                "true_heavy_s": true_h,
                "pred_tree_heavy_s": pred_h,
                "pred_b0_heavy_s": b0_h,
                "abs_err_heavy_s": round(abs(pred_h - true_h), 3),
            }
        )
    return records


def _summarize_trip_groups(records: list[dict], level_name: str, top_k: int = 10) -> dict:
    truth = np.asarray([[r["true_travel_s"], r["true_heavy_s"]] for r in records], dtype=float)
    b0_p = np.asarray([[r["pred_b0_travel_s"], r["pred_b0_heavy_s"]] for r in records], dtype=float)
    tr_p = np.asarray([[r["pred_tree_travel_s"], r["pred_tree_heavy_s"]] for r in records], dtype=float)
    overall = _compare_pair(truth, b0_p, tr_p)
    groups: dict[str, list[int]] = defaultdict(list)
    for i, r in enumerate(records):
        for tag in (
            r["mode"],
            r["slot"],
            f"peak_regime:{r['regime']}",
            f"day_type:{r['day_type']}",
            f"day:{r['day']}",
            r["scenario"],
        ):
            groups[tag].append(i)
    group_metrics = {
        k: _compare_pair(truth[idx], b0_p[idx], tr_p[idx]) for k, idx in sorted(groups.items())
    }
    return {
        "overall": overall,
        "groups": group_metrics,
        "tree_losses_vs_b0": _collect_losses(group_metrics, level_name),
        "failure_cases": _top_failures(records, top_k),
    }


def _evaluate_lodo_conformal(records: list[dict], alphas=(0.20, 0.10)) -> dict:
    """Leave-One-Day-Out cross-validation for two split-conformal ETA intervals."""
    days = sorted({r["day"] for r in records})
    if len(days) < 2:
        raise ValueError("Need at least 2 distinct days for Leave-One-Day-Out calibration")

    results = {}
    for alpha in alphas:
        nominal = round(1.0 - alpha, 2)
        label = f"nominal_{int(round(nominal * 100))}"
        results[label] = {}
        for method in ("global_symmetric_abs", "stratified_mode_peak_rel"):
            covered_all = []
            widths_s = []
            widths_pct = []
            by_day = defaultdict(list)
            by_regime = defaultdict(list)
            by_mode = defaultdict(list)
            by_day_type = defaultdict(list)
            q_per_fold = []

            for held_day in days:
                cal_fold = [r for r in records if r["day"] != held_day]
                eval_fold = [r for r in records if r["day"] == held_day]

                if method == "global_symmetric_abs":
                    q = _conformal_quantile(
                        np.asarray([abs(r["signed_err_travel_s"]) for r in cal_fold]),
                        alpha,
                    )
                    q_per_fold.append({"held_day": held_day, "q_seconds": round(q, 5)})
                else:
                    q_map = {}
                    for m in dk.MODES:
                        for reg in ("peak", "off_peak"):
                            scores = np.asarray(
                                [
                                    r["rel_abs_err_travel_s"]
                                    for r in cal_fold
                                    if r["mode"] == m and r["regime"] == reg
                                ]
                            )
                            q_map[(m, reg)] = _conformal_quantile(scores, alpha)
                    q_per_fold.append(
                        {
                            "held_day": held_day,
                            "q_rel": {f"{m}:{reg}": round(v, 5) for (m, reg), v in sorted(q_map.items())},
                        }
                    )

                q_per_fold[-1].update(n_fit=len(cal_fold), n_eval=len(eval_fold))
                for r in eval_fold:
                    y_hat = r["pred_tree_travel_s"]
                    y_true = r["true_travel_s"]
                    if method == "global_symmetric_abs":
                        low = max(0.0, y_hat - q)
                        high = y_hat + q
                    else:
                        qr = q_map[(r["mode"], r["regime"])]
                        low = max(0.0, y_hat * (1.0 - qr))
                        high = y_hat * (1.0 + qr)
                    hit = int(low <= y_true <= high)
                    width = high - low
                    covered_all.append(hit)
                    widths_s.append(width)
                    widths_pct.append(100.0 * width / y_hat)
                    by_day[held_day].append(hit)
                    by_regime[r["regime"]].append(hit)
                    by_mode[r["mode"]].append(hit)
                    by_day_type[r["day_type"]].append(hit)

            day_cov = {d: round(float(np.mean(v)), 4) for d, v in sorted(by_day.items())}
            results[label][method] = {
                "nominal_coverage": nominal,
                "alpha": alpha,
                "n_trips": len(covered_all),
                "hits": sum(covered_all),
                "by_day_hits": {d: sum(v) for d, v in sorted(by_day.items())},
                "empirical_coverage": round(float(np.mean(covered_all)), 4),
                "min_day_coverage": round(min(day_cov.values()), 4),
                "max_day_coverage": round(max(day_cov.values()), 4),
                "by_day_coverage": day_cov,
                "by_regime_coverage": {k: round(float(np.mean(v)), 4) for k, v in sorted(by_regime.items())},
                "by_mode_coverage": {k: round(float(np.mean(v)), 4) for k, v in sorted(by_mode.items())},
                "by_day_type_coverage": {
                    k: round(float(np.mean(v)), 4) for k, v in sorted(by_day_type.items())
                },
                "mean_width_s": round(float(np.mean(widths_s)), 3),
                "median_width_s": round(float(np.median(widths_s)), 3),
                "mean_width_pct_of_eta": round(float(np.mean(widths_pct)), 2),
                "fold_quantiles": q_per_fold,
            }
    return results


def audit_calibration(
    edges: dict,
    train_part: tuple,
    val_part: tuple,
    cal_part: tuple,
    nodes,
    *,
    b0_dict: dict | None = None,
    model_version: str = "dk72-demo-tree-v1",
    nodes_sha: str | None = None,
    val_edge_ref: dict | None = None,
    val_trip_ref: dict | None = None,
) -> dict:
    """Audit locked model residuals and LODO split-conformal ETA intervals on ``cal``."""
    b0 = b0_dict if b0_dict is not None else fit_b0(*train_part[:2])
    tree_fn = make_tree_fn(nodes)
    b0_fn = make_b0_fn(b0)

    if b0_dict is not None and model_version == "dk72-demo-tree-v1":
        if b0 != fit_b0(*train_part[:2]):
            raise ValueError("B0 does not reproduce from train")
    # Edge-level summary on cal for drift comparison against val.
    cal_x, cal_y, _cal_info = cal_part
    cal_b0_edge = np.asarray([b0_fn(dict(zip(ORDER, row))) for row in cal_x], dtype=float)
    cal_tr_edge = np.asarray([tree_fn(dict(zip(ORDER, row))) for row in cal_x], dtype=float)
    cal_edge_overall = _compare_pair(cal_y, cal_b0_edge, cal_tr_edge)

    val_x, val_y, _ = val_part
    val_edge_overall = _compare_pair(
        val_y, np.asarray([b0_fn(dict(zip(ORDER, row))) for row in val_x]),
        np.asarray([tree_fn(dict(zip(ORDER, row))) for row in val_x]))
    val_trip_records = _collect_trip_predictions(edges, val_part, tree_fn, b0_fn)
    cal_trip_records = _collect_trip_predictions(edges, cal_part, tree_fn, b0_fn)

    val_trip_summary = _summarize_trip_groups(val_trip_records, "val_trip_plus0", top_k=10)
    cal_trip_summary = _summarize_trip_groups(cal_trip_records, "cal_trip_plus0", top_k=10)

    # Residual diagnostics on cal trips (tree error = pred - true).
    signed_err = np.asarray([r["signed_err_travel_s"] for r in cal_trip_records], dtype=float)
    abs_err = np.abs(signed_err)
    rel_abs_err = np.asarray([r["rel_abs_err_travel_s"] for r in cal_trip_records], dtype=float)

    residuals_by_group = {}
    for m in dk.MODES:
        for reg in ("peak", "off_peak"):
            sub = [r for r in cal_trip_records if r["mode"] == m and r["regime"] == reg]
            residuals_by_group[f"{m}:{reg}"] = {
                "n": len(sub),
                "abs_err_travel_s": _residual_stats(
                    np.asarray([abs(r["signed_err_travel_s"]) for r in sub], dtype=float)
                ),
                "rel_abs_err_travel_s": _residual_stats(
                    np.asarray([r["rel_abs_err_travel_s"] for r in sub], dtype=float)
                ),
                "bias_pred_minus_true_s": round(
                    float(np.mean([r["signed_err_travel_s"] for r in sub])), 5
                ),
            }

    residuals_by_day = {}
    for day in sorted({r["day"] for r in cal_trip_records}):
        sub = [r for r in cal_trip_records if r["day"] == day]
        residuals_by_day[day] = {
            "n": len(sub),
            "day_type": sub[0]["day_type"],
            "mean_true_travel_s": round(float(np.mean([r["true_travel_s"] for r in sub])), 3),
            "mean_pred_travel_s": round(float(np.mean([r["pred_tree_travel_s"] for r in sub])), 3),
            "bias_pred_minus_true_s": round(
                float(np.mean([r["signed_err_travel_s"] for r in sub])), 3
            ),
            "mae_travel_s": round(float(np.mean([abs(r["signed_err_travel_s"]) for r in sub])), 3),
            "p90_abs_err_s": round(
                float(np.quantile([abs(r["signed_err_travel_s"]) for r in sub], 0.90)), 3
            ),
        }

    lodo = _evaluate_lodo_conformal(cal_trip_records, alphas=(0.20, 0.10))

    # Inspect worst-day gap for conservative governance decision.
    cov_90_strat = lodo["nominal_90"]["stratified_mode_peak_rel"]
    cov_90_glob = lodo["nominal_90"]["global_symmetric_abs"]

    report = {
        "audit_version": "phase03-cal-audit-v2",
        "split": "cal",
        "is_holdout": False,
        "note": (
            "Audit performed strictly on the cal split (inside development.csv) using the "
            "locked Phase 02 model. No holdout labels (test_time, test_area, stress) were accessed."
        ),
        "model_version": model_version,
        "nodes_sha256": nodes_sha,
        "unit": "seconds",
        "cal_edge_rows": int(len(cal_x)),
        "cal_trip_count": len(cal_trip_records),
        "cal_days": sorted({r["day"] for r in cal_trip_records}),
        "val_edge_overall": val_edge_overall,
        "cal_edge_overall": cal_edge_overall,
        "val_trip_plus0_detailed": val_trip_summary,
        "cal_trip_plus0_detailed": cal_trip_summary,
        "residual_diagnostics_cal_trip_plus0": {
            "signed_err_pred_minus_true_s": {
                "mean_bias": round(float(np.mean(signed_err)), 5),
                "std": round(float(np.std(signed_err)), 5),
                "p05": round(float(np.quantile(signed_err, 0.05)), 5),
                "p50": round(float(np.quantile(signed_err, 0.50)), 5),
                "p95": round(float(np.quantile(signed_err, 0.95)), 5),
            },
            "abs_err_travel_s": _residual_stats(abs_err),
            "rel_abs_err_travel_s": _residual_stats(rel_abs_err),
            "by_mode_peak_regime": residuals_by_group,
            "by_day": residuals_by_day,
        },
        "lodo_conformal_cv": lodo,
        "deployment_decision": {
            "decision": "KEEP_NULL_PENDING_HOLDOUT_VERIFICATION",
            "eta_low_s": None,
            "eta_high_s": None,
            "advice": None,
            "calibrated_interval_shipped": False,
            "reasons": [
                "Holdout splits (test_time, test_area, stress) have not yet been formally handed off by TV1, so out-of-sample interval coverage cannot be verified.",
                f"Shared day-level load makes trip exchangeability uncertain. under 7-day LODO CV at 90% nominal target, min-day coverage drops to {cov_90_glob['min_day_coverage']*100:.2f}% (global symmetric) and {cov_90_strat['min_day_coverage']*100:.2f}% (stratified mode×peak relative).",
                "Global symmetric absolute conformal intervals over-cover off-peak trips with very wide relative bands, while stratified intervals still depend on only 7 calendar days.",
                "Spatial shift (Area A → Area B in test_area) and heavy-load shift (+0.65 in stress) are outside the calibration design. No coverage guarantee is claimed.",
                "No independent ground-truth labels exist for +15/+30 shifted departures, so calibrated intervals cannot be validated for those lead times.",
                "No user survey evidence has been provided to justify automated departure advice; advice remains null.",
            ],
        },
    }
    if val_edge_ref is not None and val_trip_ref is not None:
        for measured, ref in ((val_edge_overall, val_edge_ref), (val_trip_summary["overall"], val_trip_ref)):
            for name in ("B0", "tree"):
                if measured[name]["n"] != ref[name]["n"] or any(
                    measured[name][target][metric] != ref[name][target][metric]
                    for target in ("travel_s", "heavy_s") for metric in ("mae", "rmse")
                ):
                    raise ValueError("Validation does not match the frozen Phase 02 results")
        report["cal_drift_vs_phase02_val"] = {
            "edge": _drift_against_val(cal_edge_overall, val_edge_ref),
            "trip_plus0": _drift_against_val(cal_trip_summary["overall"], val_trip_ref),
        }
    return report


def calibration_summary(report):
    """Retain aggregates, fold evidence and losses. Full diagnostics are reproducible locally."""
    out = {k: v for k, v in report.items()
           if k not in ("residual_diagnostics_cal_trip_plus0", "cal_drift_vs_phase02_val")}
    for split in ("val", "cal"):
        key = split + "_trip_plus0_detailed"
        block = out.pop(key)
        out[split + "_trip_plus0"] = {
            "overall": block["overall"], "tree_losses_vs_b0": block["tree_losses_vs_b0"]}
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--lock", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, default=ARTIFACTS)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args(argv)

    lock = read_control(args.lock)
    nodes, meta = verify_lock_against_artifacts(lock, args.artifacts)
    m, edges, parts = load_dev_with_cal(args.data)
    if m["sha256"]["development.csv"] != lock["dataset"]["development_sha256"]:
        raise ValueError("development.csv SHA-256 does not match locked manifest")
    b0 = deserialize_b0(lock["baseline_b0"]["rates"])
    report = audit_calibration(
        edges,
        parts["train"],
        parts["val"],
        parts["cal"],
        nodes,
        b0_dict=b0,
        model_version=meta["model_version"],
        nodes_sha=lock["model"]["nodes_sha256"],
        val_edge_ref=lock["phase02_validation_reference"]["edge"],
        val_trip_ref=lock["phase02_validation_reference"]["trip"],
    )
    _write_json(args.out, calibration_summary(report) if args.summary else report)
    print(
        json.dumps(
            {
                "status": report["deployment_decision"]["decision"],
                "cal_trips": report["cal_trip_count"],
                "cal_tree_trip_mae_travel_s": report["cal_trip_plus0_detailed"]["overall"]["tree"]["travel_s"]["mae"],
                "cal_b0_trip_mae_travel_s": report["cal_trip_plus0_detailed"]["overall"]["B0"]["travel_s"]["mae"],
                "lodo_90_global_cov": report["lodo_conformal_cv"]["nominal_90"]["global_symmetric_abs"]["empirical_coverage"],
                "lodo_90_strat_cov": report["lodo_conformal_cv"]["nominal_90"]["stratified_mode_peak_rel"]["empirical_coverage"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
