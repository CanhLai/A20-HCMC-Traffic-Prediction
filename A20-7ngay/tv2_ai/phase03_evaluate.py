"""Phase 03 model lock, governance guard, and single-shot holdout evaluator.

Strict governance rules:
- ``lock`` reads ONLY ``manifest.json``, ``edges.csv``, and ``development.csv``.
  It NEVER opens ``traversals.csv`` or any holdout split.
- ``evaluate`` refuses to open ``traversals.csv`` unless BOTH a verified lock
  manifest AND a matching formal handoff receipt from TV1 (Thinh) are supplied.
- ``dry-run-fixture`` verifies the evaluation code strictly on ``fixture=true``
  datasets (e.g. ``A20-7ngay/sample``) using an isolated in-memory fixture model.
- This module never retrains, tunes, or alters the locked production model.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import groupby
import json
from math import isfinite
from pathlib import Path
import subprocess
import sys

import numpy as np

from shared import contract as dk
from tv2_ai.development import load_data
from tv2_ai.evaluate import evaluate as evaluate_val_reference
from tv2_ai.evaluate import fit_b0
from tv2_ai.guards import read_json, text_id, timestamp
from tv2_ai.phase01 import hour_of_day
from tv2_ai.predictor import ARTIFACTS, ORDER, VERSION, encode, estimate, validate_tree
from verify import check as verify_dataset

A20_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PHASE02_META = A20_ROOT / "handoff" / "phase02_evidence" / "metadata.json"
DEFAULT_PHASE02_MANIFEST = A20_ROOT / "handoff" / "phase02_evidence" / "manifest.json"

LOCK_VERSION = "phase03-lock-v1"
HOLDOUT_SPLITS = ("test_time", "test_area", "stress")
PHASE02_TRAINING_COMMIT = "13c75d43e2440fadb6faa1cdef5fbbcc2ae055e3"
PHASE02_INTEGRATION_COMMIT = "b19f620d5452d0e39f062874747652ebfa1c968b"
PHASE02_REFERENCE_MANIFEST_SHA256 = (
    "9a8b15b46232ad74d9b01e7eb9b6442b9cb87737540cd69660e56ba49b321578"
)


class LockViolationError(ValueError):
    """Raised when current model/metadata diverges from the locked snapshot."""


class HoldoutBlockedError(RuntimeError):
    """Raised when holdout evaluation is invoked without TV1 handoff authorization."""


def canonical_sha256(obj) -> str:
    return sha256(encode(obj)).hexdigest()


def nodes_sha256(nodes) -> str:
    return canonical_sha256(nodes)


def serialize_b0(b0: dict[tuple[int, int], tuple[float, float]]) -> list[list[float]]:
    return [
        [int(mode), int(hour), float(travel_rate), float(heavy_rate)]
        for (mode, hour), (travel_rate, heavy_rate) in sorted(b0.items())
    ]


def deserialize_b0(rows: list[list[float]]) -> dict[tuple[int, int], tuple[float, float]]:
    return {
        (int(mode), int(hour)): (float(travel_rate), float(heavy_rate))
        for mode, hour, travel_rate, heavy_rate in rows
    }


def b0_sha256(b0: dict[tuple[int, int], tuple[float, float]]) -> str:
    return canonical_sha256(serialize_b0(b0))


def make_b0_fn(b0: dict[tuple[int, int], tuple[float, float]]):
    def baseline(f):
        t, h = b0[int(f["motorcycle"]), hour_of_day(f)]
        return t * f["length_m"], h * f["length_m"]

    return baseline


def make_tree_fn(nodes):
    return lambda f: estimate(nodes, f)


def _git_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=A20_ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _file_sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _load_artifact_pair(artifacts_dir: Path):
    meta_path = artifacts_dir / "metadata.json"
    tree_path = artifacts_dir / "tree.json"
    meta = read_json(meta_path)
    tree_bytes = tree_path.read_bytes()
    actual_sha = sha256(tree_bytes).hexdigest()
    if actual_sha != meta.get("artifact_sha256"):
        raise LockViolationError("Artifact tree.json SHA-256 mismatch against metadata.json")
    tree_obj = json.loads(tree_bytes)
    nodes = tree_obj["nodes"]
    validate_tree(nodes)
    expected_inner = {k: v for k, v in meta.items() if k != "artifact_sha256"}
    if tree_obj.get("metadata") != expected_inner:
        raise LockViolationError("Embedded tree.json metadata mismatch against metadata.json")
    return nodes, meta, actual_sha, _file_sha256(meta_path)


def build_lock_manifest(
    dev_dir: Path,
    artifacts_dir: Path = ARTIFACTS,
    *,
    phase02_meta_path: Path = DEFAULT_PHASE02_META,
    phase02_manifest_path: Path = DEFAULT_PHASE02_MANIFEST,
) -> dict:
    """Create a commit-invariant lock manifest using development data only."""
    dev_dir = Path(dev_dir)
    if (dev_dir / "traversals.csv").exists():
        # Safety guardrail: still never opened, but log via metadata field.
        traversals_present_note = "present_in_dir_but_never_opened"
    else:
        traversals_present_note = "not_present"

    m, edges, parts = load_data(dev_dir)
    nodes, meta, tree_sha, meta_sha = _load_artifact_pair(Path(artifacts_dir))
    phase02_meta = read_json(Path(phase02_meta_path))
    phase02_manifest = read_json(Path(phase02_manifest_path))

    if m["sha256"]["development.csv"] != meta["development_sha256"]:
        raise LockViolationError("development.csv SHA-256 does not match model metadata")
    if m["sha256"]["edges.csv"] != meta["edges_sha256"]:
        raise LockViolationError("edges.csv SHA-256 does not match model metadata")
    if m["sha256"]["development.csv"] != phase02_meta["development_sha256"]:
        raise LockViolationError("development.csv SHA-256 does not match Phase 02 reference")
    if m["sha256"]["edges.csv"] != phase02_meta["edges_sha256"]:
        raise LockViolationError("edges.csv SHA-256 does not match Phase 02 reference")

    reproduced_val = evaluate_val_reference(edges, parts, nodes)
    if reproduced_val != meta["validation"]:
        raise LockViolationError("Validation metrics do not match artifact metadata.json")
    if reproduced_val != phase02_meta["validation"]:
        raise LockViolationError("Validation metrics do not match Phase 02 reference metadata")

    b0 = fit_b0(*parts["train"][:2])
    b0_rows = serialize_b0(b0)

    expected_trav_sha = phase02_manifest["sha256"]["traversals.csv"]
    lock = {
        "lock_version": LOCK_VERSION,
        "status": "LOCKED_AWAITING_THINH_HOLDOUT_HANDOFF",
        "holdout_accessed_during_lock": False,
        "traversals_check": traversals_present_note,
        "git": {
            "base_main_commit": _git_head(),
            "phase02_training_commit": PHASE02_TRAINING_COMMIT,
            "phase02_integration_commit": PHASE02_INTEGRATION_COMMIT,
            "lock_training_commit": meta["training_commit"],
        },
        "dataset": {
            "schema": m["schema"],
            "feature_profile": m["feature_profile"],
            "feature_order": list(ORDER),
            "network_version": m["network_version"],
            "simulator_version": m["simulator_version"],
            "seed": m["seed"],
            "development_sha256": m["sha256"]["development.csv"],
            "edges_sha256": m["sha256"]["edges.csv"],
            "config_sha256": m["sha256"]["config.json"],
            "topology_sha256": m["sha256"]["topology.json"],
            "geometry_sha256": m["geometry_sha256"],
            "expected_holdout_traversals_sha256": expected_trav_sha,
            "phase02_reference_manifest_sha256": PHASE02_REFERENCE_MANIFEST_SHA256,
            "phase02_manifest_file_sha256": _file_sha256(Path(phase02_manifest_path)),
            "expected_time_windows": phase02_manifest["time_windows"],
            "expected_counts": phase02_manifest["counts"],
        },
        "model": {
            "model_version": meta["model_version"],
            "model_class": meta["model_class"],
            "source": meta["source"],
            "hyperparameters": meta["hyperparameters"],
            "node_count": meta["node_count"],
            "train_rows": meta["train_rows"],
            "output": meta["output"],
            "nodes_sha256": nodes_sha256(nodes),
            "artifact_sha256": tree_sha,
            "metadata_sha256": meta_sha,
            "phase02_reference_artifact_sha256": phase02_meta["artifact_sha256"],
            "python": meta["python"],
            "sklearn": meta["sklearn"],
            "numpy": meta["numpy"],
            "eta_interval_policy": {
                "eta_low_s": None,
                "eta_high_s": None,
                "advice": None,
                "calibrated": False,
            },
            "note": (
                "nodes_sha256 hashes the exact 1,009 numeric tree nodes and is invariant "
                "across Git commits; artifact_sha256 embeds training_commit."
            ),
        },
        "baseline_b0": {
            "definition": (
                "sum(travel_s)/sum(length_m) and sum(heavy_s)/sum(length_m) grouped by "
                "(motorcycle, hour_of_day) on train only (48 buckets)."
            ),
            "train_rows": len(parts["train"][0]),
            "buckets_count": len(b0_rows),
            "b0_sha256": canonical_sha256(b0_rows),
            "rates": b0_rows,
        },
        "phase02_validation_reference": reproduced_val,
        "pre_registered_evaluation_plan": {
            "splits": list(HOLDOUT_SPLITS),
            "unit": "seconds",
            "metrics": ["mae", "rmse", "bias"],
            "targets": ["travel_s", "heavy_s"],
            "levels": ["edge", "trip_plus0"],
            "lead_min_evaluated": [0],
            "plus15_plus30_policy": "EXCLUDED_UNLESS_INDEPENDENT_LABELS_EXIST",
            "stratifications": [
                "mode",
                "time_slot",
                "peak_regime",
                "day_type",
                "area",
                "route_group",
                "metres",
                "all_optional_missing",
            ],
            "failure_analysis": {
                "top_k": 10,
                "report_tree_losses_vs_b0": True,
            },
            "drift_reference": "phase02_validation",
            "governance_rule": (
                "Single-shot evaluation only after lock verification and TV1 handoff "
                "receipt. No hyperparameter selection, retraining, or model swap on holdout."
            ),
        },
    }
    lock["lock_sha256"] = canonical_sha256(lock)
    return lock


def verify_lock_manifest_self(lock: dict) -> None:
    if not isinstance(lock, dict) or lock.get("lock_version") != LOCK_VERSION:
        raise LockViolationError("Unsupported or invalid lock_version")
    recorded = lock.get("lock_sha256")
    payload = {k: v for k, v in lock.items() if k != "lock_sha256"}
    if not recorded or canonical_sha256(payload) != recorded:
        raise LockViolationError("lock_sha256 integrity check failed")


def verify_lock_against_artifacts(lock: dict, artifacts_dir: Path = ARTIFACTS):
    """Verify commit-invariant lock invariants against local model artifacts."""
    verify_lock_manifest_self(lock)
    nodes, meta, _tree_sha, _meta_sha = _load_artifact_pair(Path(artifacts_dir))
    lm = lock["model"]
    ld = lock["dataset"]
    checks = [
        (nodes_sha256(nodes), lm["nodes_sha256"], "nodes_sha256"),
        (len(nodes), lm["node_count"], "node_count"),
        (meta["node_count"], lm["node_count"], "metadata.node_count"),
        (meta["model_version"], lm["model_version"], "model_version"),
        (meta["model_class"], lm["model_class"], "model_class"),
        (meta["source"], lm["source"], "source"),
        (meta["hyperparameters"], lm["hyperparameters"], "hyperparameters"),
        (meta["train_rows"], lm["train_rows"], "train_rows"),
        (meta["schema"], ld["schema"], "schema"),
        (meta["feature_profile"], ld["feature_profile"], "feature_profile"),
        (meta["feature_order"], ld["feature_order"], "feature_order"),
        (meta["network_version"], ld["network_version"], "network_version"),
        (meta["simulator_version"], ld["simulator_version"], "simulator_version"),
        (meta["seed"], ld["seed"], "seed"),
        (meta["development_sha256"], ld["development_sha256"], "development_sha256"),
        (meta["edges_sha256"], ld["edges_sha256"], "edges_sha256"),
        (meta["validation"], lock["phase02_validation_reference"], "validation"),
    ]
    for actual, expected, field in checks:
        if actual != expected:
            raise LockViolationError(f"Lock mismatch for {field}: {actual!r} != {expected!r}")
    b0_rows = lock["baseline_b0"]["rates"]
    if canonical_sha256(b0_rows) != lock["baseline_b0"]["b0_sha256"]:
        raise LockViolationError("Baseline B0 hash mismatch inside lock manifest")
    return nodes, meta


def load_holdout_splits(
    folder: Path,
    *,
    mode: str,
    expected_network_version: str | None = None,
    expected_traversals_sha256: str | None = None,
):
    """Load and leakage-check holdout splits strictly separated by mode."""
    if mode not in ("fixture", "official"):
        raise ValueError("mode must be 'fixture' or 'official'")
    folder = Path(folder)
    manifest = read_json(folder / "manifest.json")
    if (
        manifest.get("schema") != dk.VERSION
        or manifest.get("feature_profile") != dk.FEATURE_PROFILE
        or manifest.get("source") != "synthetic"
    ):
        raise ValueError("Manifest does not match DK7.2 geometry_core synthetic schema")

    if mode == "fixture":
        if manifest.get("fixture") is not True:
            raise ValueError("Refusing to run fixture mode on a non-fixture dataset")
    else:
        if manifest.get("fixture") is not False:
            raise ValueError("Refusing to run official mode on a fixture dataset")
        if expected_network_version and manifest.get("network_version") != expected_network_version:
            raise ValueError("network_version does not match locked manifest")
        sha_map = manifest.get("sha256", {})
        for fname in ("edges.csv", "traversals.csv"):
            if fname not in sha_map:
                raise ValueError(f"Manifest missing SHA-256 for {fname}")
            actual = _file_sha256(folder / fname)
            if actual != sha_map[fname]:
                raise ValueError(f"SHA-256 mismatch for {fname}")
        if expected_traversals_sha256 and sha_map["traversals.csv"] != expected_traversals_sha256:
            raise ValueError("traversals.csv SHA-256 does not match locked expectation")

    # Verify structural invariants using DK7.2 verify.py (assertions required).
    if not __debug__:
        raise RuntimeError("Do not run with python -O; verify.py relies on assertions")
    with redirect_stdout(StringIO()):
        verify_dataset(folder)

    # Extra strict cross-split leakage checks for runs, pairs, dates, and areas.
    if mode == "official":
        windows = manifest.get("time_windows", {})
        all_dates = [d for s in dk.SPLITS for d in windows.get(s, [])]
        if not all_dates or all_dates != sorted(set(all_dates)):
            raise ValueError("Official holdout time_windows overlap or are unsorted")
    else:
        windows = None

    with (folder / "edges.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != dk.EDGE_COLS:
            raise ValueError("Unexpected edges.csv columns")
        edges = {row["edge_id"]: row for row in reader}

    runs, pairs, dates = {}, {}, {}
    by_split: dict[str, list[dict]] = defaultdict(list)
    with (folder / "traversals.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != dk.DATA_COLS:
            raise ValueError("Unexpected traversals.csv columns")
        for row in reader:
            split = row["split"]
            run_id = row["run_id"]
            pair_id = row["pair_id"]
            day = row["depart_at"][:10]
            if split not in dk.SPLITS:
                raise ValueError(f"Unknown split: {split}")
            if not text_id(run_id) or not text_id(pair_id):
                raise ValueError("Empty run_id or pair_id")
            if runs.setdefault(run_id, split) != split:
                raise ValueError(f"Cross-split run_id leakage: {run_id}")
            if pairs.setdefault(pair_id, (split, run_id, row["mode"], row["depart_at"])) != (
                split,
                run_id,
                row["mode"],
                row["depart_at"],
            ):
                raise ValueError(f"Cross-split pair_id leakage: {pair_id}")
            if windows is not None:
                if day not in windows[split]:
                    raise ValueError(f"Row day {day} outside declared window for {split}")
                if dates.setdefault(day, split) != split:
                    raise ValueError(f"Cross-split date leakage: {day}")
            edge = edges.get(row["edge_id"])
            if edge is None:
                raise ValueError(f"Unknown edge_id: {row['edge_id']}")
            if (edge["area"] == "B") != (split == "test_area"):
                raise ValueError(f"Area/split mismatch on edge {row['edge_id']} in {split}")
            if mode == "official" or split in HOLDOUT_SPLITS or split in ("train", "val"):
                by_split[split].append(row)

    selected = (
        ("train", "val", *HOLDOUT_SPLITS) if mode == "fixture" else HOLDOUT_SPLITS
    )
    return manifest, edges, {s: by_split[s] for s in selected}


def _metric_block(truth: np.ndarray, preds: np.ndarray) -> dict:
    err = np.asarray(preds, dtype=float) - np.asarray(truth, dtype=float)
    if err.ndim != 2 or err.shape[1] != 2 or len(err) == 0 or not np.isfinite(err).all():
        raise ValueError("Invalid or non-finite error array")
    out = {"n": int(len(err))}
    for col, label in zip(err.T, ("travel_s", "heavy_s")):
        out[label] = {
            "mae": round(float(np.mean(np.abs(col))), 5),
            "rmse": round(float(np.sqrt(np.mean(col ** 2))), 5),
            "bias": round(float(np.mean(col)), 5),
        }
    return out


def _compare_pair(truth: np.ndarray, b0_preds: np.ndarray, tree_preds: np.ndarray) -> dict:
    b0_m = _metric_block(truth, b0_preds)
    tree_m = _metric_block(truth, tree_preds)
    comparison = {}
    for target in ("travel_s", "heavy_s"):
        comparison[target] = {}
        for metric in ("mae", "rmse"):
            delta = round(tree_m[target][metric] - b0_m[target][metric], 5)
            base = b0_m[target][metric]
            pct = round(100.0 * delta / base, 2) if base > 0 else None
            comparison[target][metric] = {
                "delta_tree_minus_b0": delta,
                "pct_change": pct,
                "tree_worse": tree_m[target][metric] > b0_m[target][metric],
            }
    return {"B0": b0_m, "tree": tree_m, "tree_vs_b0": comparison}


def _time_slot(hour: int) -> tuple[str, str]:
    if 6 <= hour < 9:
        return "hour:06-08", "peak_regime:peak"
    if 16 <= hour < 19:
        return "hour:16-18", "peak_regime:peak"
    return "hour:other", "peak_regime:off_peak"


def _all_optional_missing(edge: dict) -> bool:
    road = (edge.get("road_class") or "unknown").strip()
    lanes = edge.get("lanes")
    speed = edge.get("maxspeed_kmh")
    return (
        road in ("", "unknown")
        and (lanes is None or str(lanes).strip() == "")
        and (speed is None or str(speed).strip() == "")
    )


def _route_group(edge_id: str, route_id: str) -> str:
    return edge_id.split(":")[0] if ":" in edge_id else route_id


def _top_failures(records: list[dict], top_k: int) -> dict:
    def rank(key: str):
        ordered = sorted(records, key=lambda r: r[key], reverse=True)
        return ordered[:top_k]

    return {
        "worst_travel_s": rank("abs_err_travel_s"),
        "worst_heavy_s": rank("abs_err_heavy_s"),
    }


def _collect_losses(groups_dict: dict, level: str) -> list[dict]:
    losses = []
    for group_name, block in sorted(groups_dict.items()):
        for target in ("travel_s", "heavy_s"):
            for metric in ("mae", "rmse"):
                cmp = block["tree_vs_b0"][target][metric]
                if cmp["tree_worse"]:
                    losses.append(
                        {
                            "level": level,
                            "group": group_name,
                            "n": block["tree"]["n"],
                            "target": target,
                            "metric": metric,
                            "b0": block["B0"][target][metric],
                            "tree": block["tree"][target][metric],
                            "delta_tree_minus_b0": cmp["delta_tree_minus_b0"],
                        }
                    )
    return losses


def _drift_against_val(split_overall: dict, val_ref_overall: dict) -> dict:
    drift = {}
    for model_name in ("B0", "tree"):
        drift[model_name] = {}
        for target in ("travel_s", "heavy_s"):
            drift[model_name][target] = {}
            for metric in ("mae", "rmse"):
                cur = split_overall[model_name][target][metric]
                ref = val_ref_overall[model_name][target][metric]
                delta = round(cur - ref, 5)
                pct = round(100.0 * delta / ref, 2) if ref > 0 else None
                drift[model_name][target][metric] = {
                    "val": ref,
                    "split": cur,
                    "delta": delta,
                    "pct_change": pct,
                }
    return drift


def score_split(
    split_name: str,
    edges: dict[str, dict],
    rows: list[dict],
    tree_fn,
    b0_fn,
    *,
    model_version: str,
    val_ref: dict | None = None,
    top_k: int = 10,
) -> dict:
    """Evaluate locked tree vs B0 at edge-level and autoregressive trip-level (+0 only)."""
    if not rows:
        raise ValueError(f"Empty split: {split_name}")

    edge_truth = []
    edge_b0 = []
    edge_tree = []
    edge_groups: dict[str, list[int]] = defaultdict(list)
    edge_records = []

    for i, row in enumerate(rows):
        edge = edges[row["edge_id"]]
        entry_dt = timestamp(row["entered_at"])
        f = dk.features(edge, row["mode"], entry_dt, profile=dk.FEATURE_PROFILE)
        t_true = float(row["travel_s"])
        h_true = float(row["heavy_s"])
        if not (isfinite(t_true) and t_true > 0 and 0 <= h_true <= t_true):
            raise ValueError(f"Invalid target in {split_name}")
        t_b0, h_b0 = map(float, b0_fn(f))
        t_tr, h_tr = map(float, tree_fn(f))
        edge_truth.append((t_true, h_true))
        edge_b0.append((t_b0, h_b0))
        edge_tree.append((t_tr, h_tr))

        slot, regime = _time_slot(entry_dt.hour)
        day_type = "day_type:weekend" if entry_dt.weekday() >= 5 else "day_type:weekday"
        length = float(edge["length_m"])
        bucket = "metres:<150" if length < 150 else "metres:150-299" if length < 300 else "metres:>=300"
        area_key = f"area:{edge['area']}"
        group_key = _route_group(row["edge_id"], row["route_id"])
        tags = [row["mode"], slot, regime, day_type, area_key, group_key, bucket]
        if _all_optional_missing(edge):
            tags.append("all_optional_missing")
        for tag in tags:
            edge_groups[tag].append(i)

        edge_records.append(
            {
                "pair_id": row["pair_id"],
                "route_id": row["route_id"],
                "seq": int(row["seq"]),
                "edge_id": row["edge_id"],
                "area": edge["area"],
                "mode": row["mode"],
                "entered_at": row["entered_at"],
                "length_m": round(length, 3),
                "true_travel_s": round(t_true, 3),
                "pred_tree_travel_s": round(t_tr, 3),
                "pred_b0_travel_s": round(t_b0, 3),
                "abs_err_travel_s": round(abs(t_tr - t_true), 3),
                "true_heavy_s": round(h_true, 3),
                "pred_tree_heavy_s": round(h_tr, 3),
                "pred_b0_heavy_s": round(h_b0, 3),
                "abs_err_heavy_s": round(abs(h_tr - h_true), 3),
            }
        )

    et = np.asarray(edge_truth, dtype=float)
    eb = np.asarray(edge_b0, dtype=float)
    etr = np.asarray(edge_tree, dtype=float)
    edge_overall = _compare_pair(et, eb, etr)
    edge_group_metrics = {
        k: _compare_pair(et[idx], eb[idx], etr[idx]) for k, idx in sorted(edge_groups.items())
    }

    # Autoregressive whole-trip rollout (+0 only: no independent +15/+30 labels exist).
    trip_truth = []
    trip_b0 = []
    trip_tree = []
    trip_groups: dict[str, list[int]] = defaultdict(list)
    trip_records = []
    unique_days = set()

    for (pair_id, route_id), group_iter in groupby(
        range(len(rows)), key=lambda idx: (rows[idx]["pair_id"], rows[idx]["route_id"])
    ):
        idx_list = list(group_iter)
        first = rows[idx_list[0]]
        dep = first["depart_at"]
        dep_dt = timestamp(dep)
        unique_days.add(str(dep_dt.date()))
        mode = first["mode"]
        edge_ids = [rows[j]["edge_id"] for j in idx_list]
        area = edges[edge_ids[0]]["area"]
        req = {
            "schema": dk.VERSION,
            "feature_profile": dk.FEATURE_PROFILE,
            "as_of": dep,
            "mode": mode,
            "reference": route_id,
            "edges": edges,
            "routes": [{"route_id": route_id, "edge_ids": edge_ids}],
        }
        t_true = float(et[idx_list, 0].sum())
        h_true = float(et[idx_list, 1].sum())
        out_b0 = dk.rollout(req, b0_fn)["results"][0]
        out_tr = dk.rollout(req, tree_fn)["results"][0]
        t_b0, h_b0 = float(out_b0["travel_s"]), float(out_b0["heavy_s"])
        t_tr, h_tr = float(out_tr["travel_s"]), float(out_tr["heavy_s"])

        trip_idx = len(trip_truth)
        trip_truth.append((t_true, h_true))
        trip_b0.append((t_b0, h_b0))
        trip_tree.append((t_tr, h_tr))

        slot, regime = _time_slot(dep_dt.hour)
        day_type = "day_type:weekend" if dep_dt.weekday() >= 5 else "day_type:weekday"
        group_key = _route_group(edge_ids[0], route_id)
        for tag in (mode, slot, regime, day_type, f"area:{area}", group_key):
            trip_groups[tag].append(trip_idx)

        trip_records.append(
            {
                "pair_id": pair_id,
                "route_id": route_id,
                "route_group": group_key,
                "area": area,
                "mode": mode,
                "depart_at": dep,
                "edge_count": len(edge_ids),
                "length_m": round(float(out_tr["length_m"]), 3),
                "true_travel_s": round(t_true, 3),
                "pred_tree_travel_s": round(t_tr, 3),
                "pred_b0_travel_s": round(t_b0, 3),
                "abs_err_travel_s": round(abs(t_tr - t_true), 3),
                "true_heavy_s": round(h_true, 3),
                "pred_tree_heavy_s": round(h_tr, 3),
                "pred_b0_heavy_s": round(h_b0, 3),
                "abs_err_heavy_s": round(abs(h_tr - h_true), 3),
            }
        )

    tt = np.asarray(trip_truth, dtype=float)
    tb = np.asarray(trip_b0, dtype=float)
    ttr = np.asarray(trip_tree, dtype=float)
    trip_overall = _compare_pair(tt, tb, ttr)
    trip_group_metrics = {
        k: _compare_pair(tt[idx], tb[idx], ttr[idx]) for k, idx in sorted(trip_groups.items())
    }

    losses = _collect_losses(edge_group_metrics, "edge") + _collect_losses(
        trip_group_metrics, "trip_plus0"
    )
    overall_losses = []
    for lvl, blk in (("edge", edge_overall), ("trip_plus0", trip_overall)):
        for target in ("travel_s", "heavy_s"):
            for metric in ("mae", "rmse"):
                cmp = blk["tree_vs_b0"][target][metric]
                if cmp["tree_worse"]:
                    overall_losses.append(
                        {
                            "level": lvl,
                            "group": "OVERALL",
                            "n": blk["tree"]["n"],
                            "target": target,
                            "metric": metric,
                            "b0": blk["B0"][target][metric],
                            "tree": blk["tree"][target][metric],
                            "delta_tree_minus_b0": cmp["delta_tree_minus_b0"],
                        }
                    )

    result = {
        "split": split_name,
        "model_version": model_version,
        "unit": "seconds",
        "days_count": len(unique_days),
        "days": sorted(unique_days),
        "edge_rows": int(len(rows)),
        "trip_count": int(len(trip_truth)),
        "lead_min_evaluated": [0],
        "plus15_plus30_evaluated": False,
        "plus15_plus30_note": (
            "Independent labels for +15/+30 shifted departures were not evaluated; "
            "only matching +0 simulated trips are scored."
        ),
        "edge": edge_overall,
        "edge_groups": edge_group_metrics,
        "trip_plus0": trip_overall,
        "trip_plus0_groups": trip_group_metrics,
        "tree_losses_vs_b0": overall_losses + losses,
        "failure_cases": {
            "edge": _top_failures(edge_records, top_k),
            "trip_plus0": _top_failures(trip_records, top_k),
        },
    }
    if val_ref is not None:
        result["drift_vs_phase02_val"] = {
            "edge": _drift_against_val(edge_overall, val_ref["edge"]),
            "trip_plus0": _drift_against_val(trip_overall, val_ref["trip"]),
        }
    return result


def evaluate_official_holdout(
    data_dir: Path,
    lock_path: Path,
    *,
    handoff_receipt_path: Path | None = None,
    artifacts_dir: Path = ARTIFACTS,
    strict: bool = False,
) -> dict:
    """Gate-protected single-shot evaluation on official TV1 holdouts."""
    lock = read_json(Path(lock_path))
    nodes, _meta = verify_lock_against_artifacts(lock, Path(artifacts_dir))
    before_nodes_sha = nodes_sha256(nodes)

    data_dir = Path(data_dir)
    traversals_path = data_dir / "traversals.csv"
    required = [
        "Thịnh xác nhận hoàn tất Phase 02 (dữ liệu, tách A/B, quản lý holdout).",
        "Gói bàn giao chính thức từ Thịnh gồm edges.csv, manifest.json, traversals.csv cho a20-synthetic-10-v1 (seed 120).",
        "Biên bản bàn giao (handoff_receipt.json) ghi sender, handoff_date, schema=DK7.2, network_version, và traversals_sha256 khớp manifest.",
    ]

    if (
        handoff_receipt_path is None
        or not Path(handoff_receipt_path).is_file()
        or not traversals_path.is_file()
    ):
        missing = []
        if handoff_receipt_path is None or not Path(handoff_receipt_path).is_file():
            missing.append("handoff_receipt.json")
        if not traversals_path.is_file():
            missing.append("traversals.csv")
        payload = {
            "status": "BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF",
            "model_locked": True,
            "model_version": lock["model"]["model_version"],
            "nodes_sha256": before_nodes_sha,
            "b0_sha256": lock["baseline_b0"]["b0_sha256"],
            "network_version": lock["dataset"]["network_version"],
            "expected_traversals_sha256": lock["dataset"]["expected_holdout_traversals_sha256"],
            "expected_splits": list(HOLDOUT_SPLITS),
            "holdout_files_opened": False,
            "missing": missing,
            "required_from_thinh": required,
            "command_when_ready": (
                "python -m tv2_ai.phase03_evaluate evaluate "
                "--data <thinh_holdout_dir> "
                "--lock handoff/phase03_evidence/model_lock.json "
                "--handoff-receipt <thinh_handoff_receipt.json> "
                "--out handoff/phase03_evidence/holdout_evaluation.json"
            ),
        }
        if strict:
            raise HoldoutBlockedError(
                "Holdout evaluation is BLOCKED awaiting formal TV1 handoff: "
                + ", ".join(missing)
            )
        return payload

    receipt = read_json(Path(handoff_receipt_path))
    for field in ("sender", "handoff_date", "schema", "network_version", "traversals_sha256"):
        if not text_id(str(receipt.get(field, ""))):
            raise ValueError(f"Handoff receipt missing required field: {field}")
    if receipt["schema"] != dk.VERSION:
        raise ValueError("Handoff receipt schema mismatch")
    if receipt["network_version"] != lock["dataset"]["network_version"]:
        raise ValueError("Handoff receipt network_version mismatch")
    if receipt["traversals_sha256"] != lock["dataset"]["expected_holdout_traversals_sha256"]:
        raise ValueError("Handoff receipt traversals_sha256 does not match locked expectation")

    manifest, edges, by_split = load_holdout_splits(
        data_dir,
        mode="official",
        expected_network_version=lock["dataset"]["network_version"],
        expected_traversals_sha256=lock["dataset"]["expected_holdout_traversals_sha256"],
    )
    b0 = deserialize_b0(lock["baseline_b0"]["rates"])
    tree_fn = make_tree_fn(nodes)
    b0_fn = make_b0_fn(b0)
    val_ref = lock["phase02_validation_reference"]
    splits_report = {}
    for split_name in HOLDOUT_SPLITS:
        splits_report[split_name] = score_split(
            split_name,
            edges,
            by_split[split_name],
            tree_fn,
            b0_fn,
            model_version=lock["model"]["model_version"],
            val_ref=val_ref,
            top_k=lock["pre_registered_evaluation_plan"]["failure_analysis"]["top_k"],
        )

    after_nodes, _ = verify_lock_against_artifacts(lock, Path(artifacts_dir))
    after_nodes_sha = nodes_sha256(after_nodes)
    if after_nodes_sha != before_nodes_sha:
        raise LockViolationError("Model artifact changed during holdout evaluation")

    return {
        "status": "EVALUATED_SINGLE_SHOT_OFFICIAL_HOLDOUT",
        "model_locked": True,
        "model_frozen_verified": True,
        "model_version": lock["model"]["model_version"],
        "nodes_sha256": after_nodes_sha,
        "b0_sha256": lock["baseline_b0"]["b0_sha256"],
        "network_version": manifest["network_version"],
        "simulator_version": manifest["simulator_version"],
        "seed": manifest["seed"],
        "traversals_sha256": manifest["sha256"]["traversals.csv"],
        "handoff_receipt": receipt,
        "splits": splits_report,
        "scope_note": (
            "Synthetic simulation evaluation only; stress split tests simulator robustness, "
            "not real-world HCMC traffic accuracy."
        ),
    }


def _fit_fixture_models(edges: dict[str, dict], train_rows: list[dict]):
    """In-memory fixture DecisionTreeRegressor + B0 fallback strictly for pipeline dry-run."""
    from sklearn.tree import DecisionTreeRegressor

    x_list = []
    y_rates = []
    totals = defaultdict(lambda: [0.0, 0.0, 0.0])
    for row in train_rows:
        edge = edges[row["edge_id"]]
        f = dk.features(edge, row["mode"], timestamp(row["entered_at"]), profile=dk.FEATURE_PROFILE)
        t, h = float(row["travel_s"]), float(row["heavy_s"])
        length = f["length_m"]
        x_list.append(tuple(f[k] for k in ORDER))
        y_rates.append((t / length, h / length))
        for key in ((int(f["motorcycle"]), hour_of_day(f)), (int(f["motorcycle"]), None)):
            totals[key][0] += length
            totals[key][1] += t
            totals[key][2] += h
    b0 = {k: (t / l, h / l) for k, (l, t, h) in totals.items()}
    reg = DecisionTreeRegressor(max_depth=6, min_samples_leaf=20, random_state=120)
    reg.fit(np.asarray(x_list, dtype=float), np.asarray(y_rates, dtype=float))

    def b0_fn(f):
        bike = int(f["motorcycle"])
        rate_t, rate_h = b0.get((bike, hour_of_day(f)), b0[(bike, None)])
        return f["length_m"] * rate_t, f["length_m"] * rate_h

    def tree_fn(f):
        row = [f[k] for k in ORDER]
        rate_t, rate_h = reg.predict([row])[0]
        return f["length_m"] * float(rate_t), f["length_m"] * float(rate_h)

    return tree_fn, b0_fn


def run_fixture_dry_run(sample_dir: Path = A20_ROOT / "sample") -> dict:
    """Test the complete Phase 03 evaluation pipeline on a fixture=true dataset."""
    manifest, edges, by_split = load_holdout_splits(Path(sample_dir), mode="fixture")
    tree_fn, b0_fn = _fit_fixture_models(edges, by_split["train"])
    val_report = score_split(
        "val",
        edges,
        by_split["val"],
        tree_fn,
        b0_fn,
        model_version="fixture-dryrun-tree",
        val_ref=None,
        top_k=5,
    )
    val_ref = {"edge": val_report["edge"], "trip": val_report["trip_plus0"]}
    splits_report = {}
    for split_name in HOLDOUT_SPLITS:
        splits_report[split_name] = score_split(
            split_name,
            edges,
            by_split[split_name],
            tree_fn,
            b0_fn,
            model_version="fixture-dryrun-tree",
            val_ref=val_ref,
            top_k=5,
        )
    return {
        "status": "PASS_FIXTURE_DRY_RUN_ONLY",
        "is_fixture_dry_run": True,
        "not_real_holdout_performance": True,
        "fixture_network_version": manifest["network_version"],
        "fixture_seed": manifest.get("seed"),
        "schema": manifest["schema"],
        "feature_profile": manifest["feature_profile"],
        "train_rows": len(by_split["train"]),
        "val_reference": {
            "edge_rows": val_report["edge_rows"],
            "trip_count": val_report["trip_count"],
            "edge": val_report["edge"],
            "trip_plus0": val_report["trip_plus0"],
        },
        "splits": splits_report,
        "note": (
            "Pipeline verification only on A20-7ngay/sample (fixture=true). "
            "Do NOT report these numbers as model or holdout performance."
        ),
    }


def _write_json(path: Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lock = sub.add_parser("lock", help="Generate commit-invariant model/B0 lock manifest")
    p_lock.add_argument("--data", type=Path, required=True)
    p_lock.add_argument("--artifacts", type=Path, default=ARTIFACTS)
    p_lock.add_argument("--out", type=Path, required=True)

    p_ver = sub.add_parser("verify-lock", help="Verify local model artifacts against lock")
    p_ver.add_argument("--lock", type=Path, required=True)
    p_ver.add_argument("--artifacts", type=Path, default=ARTIFACTS)

    p_eval = sub.add_parser("evaluate", help="Single-shot holdout evaluation (guarded)")
    p_eval.add_argument("--data", type=Path, required=True)
    p_eval.add_argument("--lock", type=Path, required=True)
    p_eval.add_argument("--handoff-receipt", type=Path, default=None)
    p_eval.add_argument("--artifacts", type=Path, default=ARTIFACTS)
    p_eval.add_argument("--allow-blocked", action="store_true")
    p_eval.add_argument("--out", type=Path, default=None)

    p_dry = sub.add_parser("dry-run-fixture", help="Test evaluation pipeline on fixture=true")
    p_dry.add_argument("--data", type=Path, default=A20_ROOT / "sample")
    p_dry.add_argument("--out", type=Path, required=True)

    args = parser.parse_args(argv)
    if args.cmd == "lock":
        lock = build_lock_manifest(args.data, args.artifacts)
        _write_json(args.out, lock)
        print(
            json.dumps(
                {
                    "status": lock["status"],
                    "model_version": lock["model"]["model_version"],
                    "nodes_sha256": lock["model"]["nodes_sha256"],
                    "b0_sha256": lock["baseline_b0"]["b0_sha256"],
                    "lock_sha256": lock["lock_sha256"],
                },
                indent=2,
            )
        )
        return 0
    if args.cmd == "verify-lock":
        lock = read_json(args.lock)
        nodes, meta = verify_lock_against_artifacts(lock, args.artifacts)
        print(
            json.dumps(
                {
                    "status": "LOCK_VERIFIED",
                    "model_version": meta["model_version"],
                    "node_count": len(nodes),
                    "nodes_sha256": nodes_sha256(nodes),
                    "artifact_sha256": meta["artifact_sha256"],
                },
                indent=2,
            )
        )
        return 0
    if args.cmd == "evaluate":
        report = evaluate_official_holdout(
            args.data,
            args.lock,
            handoff_receipt_path=args.handoff_receipt,
            artifacts_dir=args.artifacts,
            strict=False,
        )
        if args.out:
            _write_json(args.out, report)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        if report["status"] == "BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF":
            return 0 if args.allow_blocked else 2
        return 0
    if args.cmd == "dry-run-fixture":
        report = run_fixture_dry_run(args.data)
        _write_json(args.out, report)
        print(
            json.dumps(
                {
                    "status": report["status"],
                    "splits": list(report["splits"]),
                    "fixture_network_version": report["fixture_network_version"],
                },
                indent=2,
            )
        )
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
