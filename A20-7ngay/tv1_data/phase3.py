"""TV1 Phase 03. Read development or check transfer metadata. Never open holdout labels."""
import argparse
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import re

from shared import contract as dk
from tv1_data.demo_release import DEV, make_network
from tv1_data.generate import HERE, digest
from tv1_data.qa import require
from tv1_data.phase3_tables import write_summary
from tv2_ai import phase03_evaluate as ai
from tv2_ai import predictor
from tv2_ai.evaluate import fit_b0
from tv2_ai.phase03_calibration import load_dev_with_cal


def locked_release():
    """Use the exact same trust anchors, numeric tree and B0 as the sole evaluator."""
    lock = ai.read_control(ai.LOCK_PATH)
    nodes, _ = ai.verify_lock_against_artifacts(lock)
    ref = ai._reference(ai.DEFAULT_PHASE02_MANIFEST, ai.PHASE02_REFERENCE_MANIFEST_SHA256)
    ds = lock["dataset"]
    for key in ("schema", "network_version", "seed", "simulator_version",
                "feature_order", "feature_profile", "geometry_sha256"):
        require(ds[key] == ref[key], f"Lock/manifest mismatch: {key}")
    require(ds["expected_counts"] == ref["counts"] and
            ds["expected_time_windows"] == ref["time_windows"] and
            ds["expected_holdout_traversals_sha256"] == ref["sha256"]["traversals.csv"],
            "Inconsistent release plan")
    return lock, nodes, ref


def expected_splits(ref):
    """Derive per-vehicle expectations from the symmetric simulator schedule only."""
    counts = ref["counts"]
    return {
        s: dict(days=ref["time_windows"][s], trips=counts["trips"][s],
                rows=counts["by_split"][s], area="B" if s == "test_area" else "A",
                rows_by_mode={m: counts["by_split"][s] // len(dk.MODES) for m in dk.MODES},
                trips_by_mode={m: counts["trips"][s] // len(dk.MODES) for m in dk.MODES})
        for s in dk.SPLITS
    }


def summarize_trips(info, paths, ref):
    """Check the full route, identity and departure grid in addition to TV2's row checks."""
    rows, trips, days, seen = Counter(), Counter(), set(), set()
    for pair, group in groupby(info, key=lambda item: item[0]):
        trip = list(group)
        _, mode, depart, first = trip[0]
        sid = first.split(":")[0]
        t = dk.when(depart)
        minute = t.hour * 60 + t.minute
        day = str(t.date())
        require(sid.startswith("S") and sid in paths and
                trip == [(pair, mode, depart, eid) for eid in paths[sid]], "Wrong V3 topology")
        require(pair == f"{ref['seed']}:{day}:{minute}:{mode}:{sid}" and pair not in seen
                and mode in dk.MODES and minute in ref["config"]["departure_minutes"]
                and not (t.second or t.microsecond), "Invalid or duplicate trip")
        seen.add(pair)
        days.add(day)
        trips[mode] += 1
        rows[mode] += len(trip)
    return dict(days=sorted(days), trips=len(seen), rows=sum(rows.values()), area="A",
                rows_by_mode=dict(rows), trips_by_mode=dict(trips))


def example(nodes, edges, paths, train):
    """Trace a fixed training row to the API request without using future entry labels."""
    x, y, info = train
    pair = "120:2026-01-05:450:motorcycle:S01"
    i = next(i for i, item in enumerate(info) if item[0] == pair)
    _, mode, depart, first = info[i]
    f = dk.features(edges[first], mode, depart)
    require(tuple(x[i]) == predictor.vector(f), "Training and inference vectors differ")
    prediction = predictor.estimate(nodes, f)
    req = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE, mode=mode,
               as_of=depart, reference="R0", edges=edges,
               routes=[dict(route_id="R0", edge_ids=paths["S01"])])
    result = dk.rollout(req, ai.make_tree_fn(nodes))
    return dict(split="train", pair_id=pair, seq=0, edge_id=first, features=f,
                label_s=y[i].tolist(), prediction_s=list(prediction),
                api_request=dict(input_type="sample", scenario_id="S01", mode=mode, as_of=depart),
                dk72_response=result)


def development(folder):
    require(not (folder / "traversals.csv").exists(), "Use a development-only directory")
    lock, nodes, ref = locked_release()
    cfg = ai.read_control(HERE / "demo_config.json")
    require(dict(cfg, extra_load=0.0) == ref["config"], "Simulator configuration drift")
    network, paths, sources = make_network(cfg)
    require(sources == ref["geometry_sha256"], "Scenario source drift")
    for name in ("config.json", "topology.json"):
        ai._regular(folder / name)
    manifest, edges, parts = load_dev_with_cal(folder)
    require(all(set(manifest["counts"][k]) == set(DEV) for k in ("by_split", "trips", "days"))
            and set(manifest["sha256"]) == {"config.json", "topology.json", "edges.csv", "development.csv"},
            "Expected development manifest")
    require(len(edges) == ref["counts"]["edges"] and edges == {
        eid: {k: str(v) if v is not None else "" for k, v in e.items()}
        for eid, e in network.items()}, "Edges differ from V3 geometry")
    a, b = [[float(e["mid_lon"]) for e in edges.values() if e["area"] == area] for area in "AB"]
    require(max(a) < min(b), "Areas overlap")
    expected = expected_splits(ref)
    observed = {s: summarize_trips(parts[s][2], paths, ref) for s in DEV}
    require(observed == {s: expected[s] for s in DEV}, "Wrong development splits")
    counts = manifest["counts"]
    require(counts["edges"] == len(edges) and counts["traversals"] == sum(
        observed[s]["rows"] for s in DEV) and counts["by_mode"] == {
            m: sum(observed[s]["rows_by_mode"][m] for s in DEV) for m in dk.MODES},
            "Development totals differ")
    b0 = fit_b0(*parts["train"][:2])
    require(ai.b0_sha256(b0) == ai.B0_SHA, "Train-only B0 differs from lock")
    return dict(status="DEVELOPMENT_ONLY", holdout_files_opened=False,
                network_version=ref["network_version"], simulator_version=ref["simulator_version"],
                seed=ref["seed"], schema=ref["schema"], feature_order=ref["feature_order"],
                model_version=lock["model"]["model_version"], nodes_sha256=ai.nodes_sha256(nodes),
                b0_sha256=ai.b0_sha256(b0), lock_sha256=lock["lock_sha256"],
                edges_sha256=manifest["sha256"]["edges.csv"],
                development_sha256=manifest["sha256"]["development.csv"],
                edges_by_area={"A": len(a), "B": len(b)}, observed_development=observed,
                expected_only={s: expected[s] for s in ai.HOLDOUT_SPLITS},
                example=example(nodes, edges, paths, parts["train"]))


def preflight(folder, receipt_sha256, no_prior_run):
    """Receiver check only. No label hashing, reservation, receipt creation or evaluation."""
    lock, _, ref = locked_release()
    require(no_prior_run is True, "Confirm no previous attempt with TV1 across all machines")
    for name in ("official.jsonl", "holdout_evaluation.json", "aggregates.json", "summary.md"):
        path = ai.PRIVATE / name
        require(not path.exists() and not path.is_symlink(), "Prior official attempt or result")
    require(re.fullmatch(r"[0-9a-f]{64}", receipt_sha256 or ""),
            "Independent receipt SHA-256 required")
    receipt = ai._regular(folder / "handoff_receipt.json")
    require(digest(receipt) == receipt_sha256, "Receipt SHA-256 mismatch")
    record = ai._check_receipt(receipt, lock)
    # TV2 requires five fields. Reject any conflicting optional provenance as well.
    extra = {k: ref[k] for k in ("source", "fixture", "seed", "simulator_version", "feature_profile")}
    extra.update(lock_sha256=lock["lock_sha256"], model_version=lock["model"]["model_version"])
    for key, value in extra.items():
        if key in record:
            require(predictor.encode(record[key]) == predictor.encode(value), f"Conflicting {key}")
    manifest = ai._reference(folder / "manifest.json", ai.PHASE02_REFERENCE_MANIFEST_SHA256)
    require(record["traversals_sha256"] == manifest["sha256"]["traversals.csv"],
            "Receipt and release disagree")
    require(digest(ai._regular(folder / "edges.csv")) == ref["sha256"]["edges.csv"],
            "Wrong edges.csv")
    ai._regular(folder / "traversals.csv")  # stat only. TV2 reserves the sole read.
    require(digest(receipt) == receipt_sha256, "Receipt changed during preflight")
    return dict(status="METADATA_ONLY", holdout_files_opened=False, labels_sha256_verified=False,
                lock_sha256=lock["lock_sha256"], expected_only=expected_splits(ref))


def reconcile_counts(report, ref):
    """Read only denominators from Lai's aggregate export, never recompute scores."""
    expected = expected_splits(ref)
    require(set(report["splits"]) == set(ai.HOLDOUT_SPLITS), "Missing or extra split")
    for name, block in report["splits"].items():
        plan = expected[name]
        require(block["split"] == name and block["days"] == plan["days"] and
                block["days_count"] == len(plan["days"]) and block["edge_rows"] == plan["rows"]
                and block["trip_count"] == plan["trips"] and block["lead_min_evaluated"] == [0]
                and block["plus15_plus30_evaluated"] is False, f"Unexpected coverage: {name}")
        for level, unit in (("edge", "rows"), ("trip_plus0", "trips")):
            groups = block[level + "_groups"]
            area = "area:" + plan["area"]
            require({g for g in groups if g.startswith("area:")} == {area}, "Wrong area")
            for model in ("B0", "tree"):
                require(block[level][model]["n"] == groups[area][model]["n"] == plan[unit],
                        f"Unmatched {name} {level}")
                for mode in dk.MODES:
                    require(groups[mode][model]["n"] == plan[unit + "_by_mode"][mode],
                            f"Wrong mode counts: {name} {level}")
    return dict(status="AGGREGATE_COUNTS_MATCH", holdout_files_opened=False,
                checked_splits=list(ai.HOLDOUT_SPLITS))


def reconcile(path, receipt_sha256, *, summary_md=False):
    lock, _, ref = locked_release()
    require(re.fullmatch(r"[0-9a-f]{64}", receipt_sha256 or ""),
            "Independent receipt SHA-256 required")
    report = ai.read_control(path)
    required = dict(status="EVALUATED_SINGLE_SHOT_OFFICIAL_HOLDOUT",
                    lock_sha256=lock["lock_sha256"], model_version=lock["model"]["model_version"],
                    nodes_sha256=ai.NODES_SHA, b0_sha256=ai.B0_SHA, receipt_sha256=receipt_sha256,
                    traversals_sha256=ref["sha256"]["traversals.csv"], seed=ref["seed"],
                    network_version=ref["network_version"], simulator_version=ref["simulator_version"])
    require(all(report.get(k) == v for k, v in required.items()), "Wrong report provenance")
    require(all("failure_cases" not in block for block in report["splits"].values()),
            "Use Lai's aggregate export only")
    result = reconcile_counts(report, ref)
    if summary_md:
        # Project the same validated object. Never reopen the input or the detailed report.
        require(report.get("model_locked") is True and report.get("model_frozen_verified") is True
                and "is_fixture_dry_run" not in report, "Expected a frozen model report")
        write_summary(report["splits"], lock["phase02_validation_reference"], ai.PRIVATE)
        result["summary_written"] = True
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    dev = commands.add_parser("development", help="Audit --development-only output")
    dev.add_argument("--data", type=Path, required=True)
    check = commands.add_parser("preflight", help="Check a private transfer without reading labels")
    check.add_argument("--data", type=Path, required=True)
    check.add_argument("--receipt-sha256", help="Lowercase digest confirmed separately with TV1")
    check.add_argument("--confirm-no-prior-run", action="store_true",
                       help="Use only after checking the group's cross-machine history")
    review = commands.add_parser("reconcile", help="Check sample counts in TV2 aggregate JSON")
    review.add_argument("--report", type=Path, required=True)
    review.add_argument("--receipt-sha256", required=True)
    review.add_argument("--summary-md", action="store_true",
                        help="Write aggregate tables to reports/private/phase03/summary.md once")
    args = parser.parse_args(argv)
    try:
        if args.action == "development":
            report = development(args.data)
        elif args.action == "reconcile":
            report = reconcile(args.report, args.receipt_sha256, summary_md=args.summary_md)
        else:
            report = preflight(args.data, args.receipt_sha256, args.confirm_no_prior_run)
    except (ValueError, KeyError, OSError, TypeError, AttributeError, predictor.ModelError) as exc:
        status = {"preflight": ai.BLOCKED, "development": "INVALID_DEVELOPMENT",
                  "reconcile": "INVALID_AGGREGATE"}[args.action]
        print(json.dumps(dict(status=status, error=str(exc), holdout_files_opened=False)))
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
