"""Phase 03 model lock, governance guard, and single-shot holdout evaluator.

Strict governance rules:
- ``lock`` checks the frozen export, release metadata and development data.
  It NEVER opens ``traversals.csv`` or any holdout split.
- ``evaluate`` refuses to open ``traversals.csv`` unless BOTH a verified lock
  manifest AND a matching formal handoff receipt from TV1 (Thinh) are supplied.
- ``dry-run-fixture`` verifies the evaluation code strictly on ``fixture=true``
  datasets (e.g. ``A20-7ngay/sample``) using an isolated in-memory fixture model.
- This module never retrains, tunes, or alters the locked production model.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import csv
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import groupby
import json
from math import isfinite
from pathlib import Path
import re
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


# Trust anchors are reviewed with the code, never supplied by the lock being checked.
LOCK_PATH = A20_ROOT / "handoff/phase03_evidence/model_lock.json"
LOCK_SHA = "e05ec3f3b10b6fe3bec1a2673a24139c958cb2703fb59b7d37c85b3311c547d6"
NODES_SHA = "e92f1666d6b3b4e8edfbc8044f42aea82f956293755ff7214cbec7f3eac3b6bb"
B0_SHA = "acad46c1fd545c0448b39dc5d9137e829a194612cafd7373d7991edcb4eb3264"
PHASE02_META_SHA = "d32164e0851c9be24ab30e00ac827326fd4b6568f1fe7bd553c66b1104ec2b88"
PRIVATE = A20_ROOT / "reports/private/phase03"
BLOCKED = "BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF"
VN = timezone(timedelta(hours=7))


def _regular(path: Path) -> Path:
    """Do not follow aliases from a permitted input name to reserved labels."""
    if (path.is_symlink() or path.resolve().name.casefold() != path.name.casefold()
            or not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError(f"Expected a regular, unaliased file: {path.name}")
    return path


def read_control(path: Path) -> dict:
    path = Path(path)
    if path.suffix.lower() != ".json":
        raise ValueError("Expected JSON control file")
    value = read_json(_regular(path))
    if not isinstance(value, dict):
        raise ValueError("Expected JSON object")
    return value


def _reference(path: Path, expected: str) -> dict:
    # Git checkouts can convert JSON line endings. CSV digests are exact.
    if sha256(_regular(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
        raise LockViolationError(f"Phase 02 reference changed: {path.name}")
    return read_control(path)


def verify_lock_manifest_self(lock: dict) -> None:
    if not isinstance(lock, dict) or lock.get("lock_version") != LOCK_VERSION:
        raise LockViolationError("Invalid lock_version")
    payload = {k: v for k, v in lock.items() if k != "lock_sha256"}
    if lock.get("lock_sha256") != LOCK_SHA or canonical_sha256(payload) != LOCK_SHA:
        raise LockViolationError("Lock does not match the reviewed Phase 03 snapshot")
    if canonical_sha256(lock["baseline_b0"]["rates"]) != B0_SHA:
        raise LockViolationError("B0 differs from the train-only baseline")


def verify_lock_against_artifacts(lock: dict, artifacts_dir: Path = ARTIFACTS):
    """Bind the live pair to both the frozen lock and the original Phase 02 bytes."""
    verify_lock_manifest_self(lock)
    ref = _reference(DEFAULT_PHASE02_META, PHASE02_META_SHA)
    _reference(DEFAULT_PHASE02_MANIFEST, PHASE02_REFERENCE_MANIFEST_SHA256)
    folder = Path(artifacts_dir)
    meta = read_control(folder / "metadata.json")
    tree = read_control(folder / "tree.json")
    nodes = tree.get("nodes")
    if (not isinstance(nodes, list) or len(nodes) != 1009 or nodes_sha256(nodes) != NODES_SHA
            or VERSION != ref["model_version"] or list(ORDER) != ref["feature_order"]
            or dk.VERSION != ref["schema"] or dk.FEATURE_PROFILE != ref["feature_profile"]):
        raise LockViolationError("Frozen nodes or DK7.2 feature contract changed")
    validate_tree(nodes)
    # Reconstruct the original export with its original provenance. Only the
    # revision and Python patch version may differ in a new setup.
    original_sha = ref.pop("artifact_sha256")
    if canonical_sha256({"metadata": ref, "nodes": nodes}) != original_sha:
        raise LockViolationError("Cannot reproduce Phase 02 tree.json")
    revision, python = meta.get("training_commit"), meta.get("python")
    if (not text_id(revision) or not re.fullmatch("[0-9a-f]{40}", revision)
            or not text_id(python) or not re.fullmatch(r"3\.12\.\d+", python)):
        raise LockViolationError("Invalid training provenance")
    inner = dict(ref, training_commit=revision, python=python)
    expected = encode(dict(metadata=inner, nodes=nodes))
    expected_meta = dict(inner, artifact_sha256=sha256(expected).hexdigest())
    if ((folder / "tree.json").read_bytes() != expected
            or encode(meta) != encode(expected_meta)):
        raise LockViolationError("Tree or metadata differ from the locked export")
    return nodes, meta


def check_development(root: Path) -> dict:
    """Pin both CSV hashes and the release identity before reading any development rows."""
    m = read_control(root / "manifest.json")
    ref = _reference(DEFAULT_PHASE02_MANIFEST, PHASE02_REFERENCE_MANIFEST_SHA256)
    lock = read_control(LOCK_PATH)
    verify_lock_manifest_self(lock)
    for key in ("schema", "source", "fixture", "feature_profile", "feature_order", "seed",
                "network_version", "simulator_version", "time_windows", "config", "geometry_sha256"):
        if encode(m.get(key)) != encode(ref[key]):
            raise LockViolationError(f"Development manifest mismatch: {key}")
    for name in ("edges.csv", "development.csv", "config.json", "topology.json"):
        declared = m.get("sha256", {}).get(name)
        expected = ref["sha256"][name]
        path = root / name
        if name.endswith(".json"):
            # The original Windows lock recorded CRLF, TV1 recorded LF.
            if declared not in (expected, lock["dataset"][path.stem + "_sha256"]):
                raise LockViolationError(f"Unexpected release hash: {name}")
            if path.exists() and sha256(_regular(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected:
                raise LockViolationError(f"Changed release file: {name}")
        elif declared != expected:
            raise LockViolationError(f"Unexpected release hash: {name}")
        else:
            _regular(path)
    for key in ("by_split", "trips", "days"):
        for split in ("train", "val", "cal"):
            if m.get("counts", {}).get(key, {}).get(split) != ref["counts"][key][split]:
                raise LockViolationError(f"Unexpected {key} for {split}")
    return m


def build_lock_manifest(dev_dir: Path, artifacts_dir: Path = ARTIFACTS) -> dict:
    """Reproduce the frozen snapshot, never mint a new lock for arbitrary inputs."""
    lock = read_control(LOCK_PATH)
    nodes, _ = verify_lock_against_artifacts(lock, artifacts_dir)
    check_development(Path(dev_dir))
    _, edges, parts = load_data(Path(dev_dir))
    if b0_sha256(fit_b0(*parts["train"][:2])) != B0_SHA:
        raise LockViolationError("B0 recomputed from train differs")
    if evaluate_val_reference(edges, parts, nodes) != lock["phase02_validation_reference"]:
        raise LockViolationError("Phase 02 validation does not reproduce")
    return lock


def _parse_splits(manifest, edge_bytes, traversal_bytes):
    """Parse the exact bytes checked by the caller. No path-based official loader."""
    def rows(raw, columns):
        reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""))
        if reader.fieldnames != columns:
            raise ValueError("Unexpected CSV columns")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Malformed CSV row")
            yield row

    version = manifest["network_version"]
    edges = {}
    for edge in rows(edge_bytes, dk.EDGE_COLS):
        key = edge["edge_id"]
        if (not text_id(key) or key in edges or edge["area"] not in ("A", "B")
                or edge["network_version"] != version):
            raise ValueError("Invalid edge or network")
        edges[key] = edge

    runs, pairs, dates = {}, {}, {}
    seen, days, trips = set(), defaultdict(set), Counter()
    modes, counts = Counter(), Counter()
    prev = None
    by_split = defaultdict(list)
    windows = manifest.get("time_windows")
    for row in rows(traversal_bytes, dk.DATA_COLS):
        split, run, pair, route = (row[k] for k in ("split", "run_id", "pair_id", "route_id"))
        if (split not in dk.SPLITS or row["mode"] not in dk.MODES
                or not all(map(text_id, (run, pair, route))) or row["network_version"] != version):
            raise ValueError("Invalid traversal identity")
        dep, entry = timestamp(row["depart_at"]), timestamp(row["entered_at"])
        day = dep.date().isoformat()
        key = (split, run, row["mode"], dep)
        if runs.setdefault(run, split) != split:
            raise ValueError("Cross-split run_id leakage")
        if pairs.setdefault(pair, key) != key:
            raise ValueError("Cross-split or inconsistent pair_id")
        if dates.setdefault(day, split) != split or (windows and day not in windows[split]):
            raise ValueError("Cross-split date or wrong window")
        edge = edges.get(row["edge_id"])
        if not edge or (edge["area"] == "B") != (split == "test_area"):
            raise ValueError("Area/split mismatch")
        trip = (pair, route)
        if trip != prev:
            if trip in seen:
                raise ValueError("Non-contiguous trip")
            seen.add(trip)
            trips[split] += 1
            prev, seq, expected = trip, 0, dep
        t, h = float(row["travel_s"]), float(row["heavy_s"])
        if (int(row["seq"]) != seq or not (isfinite(t) and t > 0 and 0 <= h <= t)
                or abs((entry - expected).total_seconds()) > (.11 if manifest["fixture"] else 0)):
            raise ValueError("Invalid sequence, timestamp or label")
        expected = entry + timedelta(seconds=t)
        if entry.date() != dep.date() or expected.date() != dep.date():
            raise ValueError("Traversal crosses day boundary")
        seq += 1
        counts[split] += 1
        modes[row["mode"]] += 1
        days[split].add(day)
        if split in HOLDOUT_SPLITS or (manifest["fixture"] and split in ("train", "val")):
            by_split[split].append(row)

    if set(counts) != set(dk.SPLITS):
        raise ValueError("Missing split")
    if not manifest["fixture"]:
        observed = dict(edges=len(edges), trips=trips, by_split=counts, by_mode=modes,
                        traversals=sum(counts.values()), days={s: len(v) for s, v in days.items()})
        if observed != manifest["counts"] or any(sorted(days[s]) != windows[s] for s in dk.SPLITS):
            raise ValueError("Counts or calendar differ from the locked manifest")
        if max(float(e["mid_lon"]) for e in edges.values() if e["area"] == "A") >= min(
                float(e["mid_lon"]) for e in edges.values() if e["area"] == "B"):
            raise ValueError("Area B is not spatially separated")
    return edges, by_split


def load_holdout_splits(folder: Path, *, mode: str):
    """Only the checked-in fixture is accessible without the official gate."""
    if mode != "fixture":
        raise HoldoutBlockedError("Use evaluate_official_holdout with a verified receipt")
    sample = A20_ROOT / "sample"
    if Path(folder).resolve() != sample.resolve() or sample.is_symlink():
        raise ValueError("Fixture mode is limited to the repository sample")
    manifest = read_control(sample / "manifest.json")
    if manifest.get("fixture") is not True or manifest.get("network_version") != "fixture-1":
        raise ValueError("Expected the DK7.2 sample fixture")
    if not __debug__:
        raise RuntimeError("Do not run with python -O")
    edge_bytes = _regular(sample / "edges.csv").read_bytes()
    data = _regular(sample / "traversals.csv").read_bytes()
    if sha256(data.replace(b"\r\n", b"\n")).hexdigest() != (
            "687887274000e293759c898e37bcb2006625737db4d356a6ce5a9776f617cc0a"):
        raise ValueError("Fixture traversal file changed")
    with redirect_stdout(StringIO()):
        verify_dataset(sample)
    edges, splits = _parse_splits(manifest, edge_bytes, data)
    return manifest, edges, splits


def _metric_block(truth: np.ndarray, preds: np.ndarray) -> dict:
    if np.shape(preds) != np.shape(truth):
        raise ValueError("Unmatched truth/prediction arrays")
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
        if row["split"] != split_name:
            raise ValueError("Mixed evaluation splits")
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


def _check_receipt(path: Path, lock: dict) -> dict:
    receipt = read_control(path)
    sender = receipt.get("sender")
    if not text_id(sender) or sender.strip().casefold() not in (
            "thịnh", "thinh", "lê hướng tiến thịnh", "le huong tien thinh"):
        raise ValueError("Invalid TV1 sender")
    day = receipt.get("handoff_date")
    try:
        when = date.fromisoformat(day)
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid handoff_date") from exc
    if day != when.isoformat() or not date(2026, 12, 30) <= when <= datetime.now(VN).date():
        raise ValueError("Invalid handoff_date for the frozen release")
    ds = lock["dataset"]
    for field, expected in (("schema", ds["schema"]), ("network_version", ds["network_version"]),
                            ("traversals_sha256", ds["expected_holdout_traversals_sha256"])):
        if receipt.get(field) != expected:
            raise ValueError(f"Handoff receipt mismatch: {field}")
    return receipt


def evaluate_official_holdout(
    data_dir: Path,
    lock_path: Path,
    *,
    handoff_receipt_path: Path | None = None,
    receipt_sha256: str | None = None,
    artifacts_dir: Path = ARTIFACTS,
    strict: bool = False,
) -> dict:
    """The sole official reader. The receipt digest must be confirmed separately with TV1."""
    lock = read_control(lock_path)
    nodes, meta = verify_lock_against_artifacts(lock, artifacts_dir)
    folder = Path(data_dir)
    path = Path(handoff_receipt_path) if handoff_receipt_path else None
    missing = [name for name in ("manifest.json", "edges.csv", "traversals.csv")
               if not (folder / name).is_file()]
    if path is None or not path.is_file():
        missing.append("handoff_receipt.json")
    else:
        if path.name != "handoff_receipt.json":
            raise ValueError("Expected handoff_receipt.json from TV1")
        if receipt_sha256 and sha256(_regular(path).read_bytes()).hexdigest() != receipt_sha256:
            raise ValueError("TV1 receipt SHA-256 mismatch")
        receipt = _check_receipt(path, lock)
        if (folder / "manifest.json").is_file():
            manifest = _reference(_regular(folder / "manifest.json"), PHASE02_REFERENCE_MANIFEST_SHA256)
            if receipt["traversals_sha256"] != manifest["sha256"]["traversals.csv"]:
                raise ValueError("Receipt and manifest disagree")
        if receipt_sha256 and sha256(path.read_bytes()).hexdigest() != receipt_sha256:
            raise ValueError("TV1 receipt SHA-256 mismatch")
    if not receipt_sha256:
        missing.append("independently confirmed receipt SHA-256")
    if missing:
        if strict:
            raise HoldoutBlockedError(BLOCKED + " " + ", ".join(missing))
        return dict(status=BLOCKED, model_locked=True, model_version=meta["model_version"],
                    nodes_sha256=NODES_SHA, b0_sha256=B0_SHA, network_version=meta["network_version"],
                    expected_traversals_sha256=lock["dataset"]["expected_holdout_traversals_sha256"],
                    expected_splits=list(HOLDOUT_SPLITS), holdout_files_opened=False, missing=missing)

    edge_bytes = _regular(folder / "edges.csv").read_bytes()
    if sha256(edge_bytes).hexdigest() != manifest["sha256"]["edges.csv"]:
        raise ValueError("Wrong edges.csv for the locked release")
    labels = _regular(folder / "traversals.csv")
    PRIVATE.mkdir(parents=True, exist_ok=True)
    log = PRIVATE / "official.jsonl"
    result_path = PRIVATE / "holdout_evaluation.json"
    if result_path.exists():
        raise HoldoutBlockedError("Official results already exist")
    # Reserve atomically before the first label read. A failure stays recorded,
    # including on process interruption. A second attempt needs manual review.
    try:
        journal = log.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise HoldoutBlockedError("Official evaluation already started in this checkout") from exc
    with journal:
        def record(event, **details):
            journal.write(json.dumps(dict(event=event, at=datetime.now(VN).isoformat(), **details)) + "\n")
            journal.flush()

        record("started", lock_sha256=LOCK_SHA, receipt_sha256=receipt_sha256,
               artifact_sha256=meta["artifact_sha256"], training_commit=meta["training_commit"],
               traversals_sha256=receipt["traversals_sha256"])
        try:
            data = labels.read_bytes()
            if sha256(data).hexdigest() != receipt["traversals_sha256"]:
                raise ValueError("Wrong traversals.csv SHA-256")
            edges, splits = _parse_splits(manifest, edge_bytes, data)
            b0 = make_b0_fn(deserialize_b0(lock["baseline_b0"]["rates"]))
            reports = {}
            for name in HOLDOUT_SPLITS:
                reports[name] = score_split(
                    name, edges, splits[name], make_tree_fn(nodes), b0,
                    model_version=meta["model_version"], val_ref=lock["phase02_validation_reference"],
                    top_k=lock["pre_registered_evaluation_plan"]["failure_analysis"]["top_k"],
                )
            _, after = verify_lock_against_artifacts(read_control(lock_path), artifacts_dir)
            if after != meta or sha256(path.read_bytes()).hexdigest() != receipt_sha256:
                raise LockViolationError("Artifact or receipt changed during evaluation")
            report = dict(status="EVALUATED_SINGLE_SHOT_OFFICIAL_HOLDOUT", model_locked=True,
                          model_frozen_verified=True, lock_sha256=LOCK_SHA, nodes_sha256=NODES_SHA,
                          b0_sha256=B0_SHA, model_version=meta["model_version"],
                          network_version=meta["network_version"], simulator_version=meta["simulator_version"],
                          seed=meta["seed"], receipt_sha256=receipt_sha256,
                          traversals_sha256=receipt["traversals_sha256"], splits=reports,
                          scope_note="Synthetic only. Area B also changes dates. Stress is a separate load test.")
            with result_path.open("x", encoding="utf-8") as out:
                json.dump(report, out, indent=2, allow_nan=False)
            record("completed", report_sha256=sha256(result_path.read_bytes()).hexdigest())
            return report
        except Exception as exc:
            record("failed", error=type(exc).__name__)
            raise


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
        report = splits_report[split_name]
        report["drift_vs_fixture_val"] = report.pop("drift_vs_phase02_val")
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


def aggregate_report(report):
    """Whitelist aggregate fields. Keep label-level diagnostics local."""
    keys = ("split", "model_version", "unit", "days_count", "days", "edge_rows",
            "trip_count", "lead_min_evaluated", "plus15_plus30_evaluated",
            "plus15_plus30_note", "edge", "edge_groups", "trip_plus0", "trip_plus0_groups",
            "tree_losses_vs_b0", "drift_vs_phase02_val", "drift_vs_fixture_val")
    return dict(report, splits={name: {k: block[k] for k in keys if k in block}
                                for name, block in report["splits"].items()})


def fixture_summary(report):
    """Keep the checked-in fixture proof small, with no individual labels."""
    return {
        **{k: v for k, v in report.items() if k not in ("splits", "val_reference")},
        "splits": {name: dict(edge_rows=r["edge_rows"], trip_count=r["trip_count"],
                              lead_min_evaluated=r["lead_min_evaluated"],
                              losses=len(r["tree_losses_vs_b0"]))
                   for name, r in report["splits"].items()},
    }


def _write_json(path: Path, payload: dict) -> None:
    path = Path(path)
    if (path.suffix.lower() != ".json" or path.is_symlink()
            or (path.exists() and path.stat().st_nlink != 1)):
        raise ValueError("Expected JSON output")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n",
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lock = sub.add_parser("lock", help="Reproduce the reviewed lock using train and validation")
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
    p_eval.add_argument("--receipt-sha256", help="Digest confirmed directly with TV1")
    p_eval.add_argument("--out", type=Path, default=None)

    p_dry = sub.add_parser("dry-run-fixture", help="Test evaluation pipeline on fixture=true")
    p_dry.add_argument("--data", type=Path, default=A20_ROOT / "sample")
    p_dry.add_argument("--out", type=Path, required=True)

    p_dry.add_argument("--summary", action="store_true")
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
        lock = read_control(args.lock)
        nodes, meta = verify_lock_against_artifacts(lock, args.artifacts)
        print(
            json.dumps(
                {
                    "status": "LOCK_VERIFIED",
                    "model_version": meta["model_version"],
                    "node_count": len(nodes),
                    "b0_sha256": B0_SHA,
                    "lock_sha256": LOCK_SHA,
                    "nodes_sha256": nodes_sha256(nodes),
                    "artifact_sha256": meta["artifact_sha256"],
                },
                indent=2,
            )
        )
        return 0
    if args.cmd == "evaluate":
        if args.out and (args.out.suffix.lower() != ".json" or args.out.is_symlink()
                         or args.out.resolve() == (PRIVATE / "holdout_evaluation.json").resolve()):
            parser.error("Choose a separate JSON path for the aggregate export")
        if args.out and args.out.exists() and args.handoff_receipt and args.receipt_sha256:
            parser.error("Refusing to overwrite a previous export")
        report = evaluate_official_holdout(
            args.data,
            args.lock,
            handoff_receipt_path=args.handoff_receipt,
            receipt_sha256=args.receipt_sha256,
            artifacts_dir=args.artifacts,
            strict=False,
        )
        if report["status"] == BLOCKED:
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 2
        # Keep the detailed failure cases in ignored storage. Only aggregate
        # metrics may be exported, never the receipt or ground-truth rows.
        if args.out:
            _write_json(args.out, aggregate_report(report))
        print(json.dumps({"status": report["status"], "lock_sha256": LOCK_SHA}))
        return 0
    if args.cmd == "dry-run-fixture":
        report = run_fixture_dry_run(args.data)
        _write_json(args.out, fixture_summary(report) if args.summary else report)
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
