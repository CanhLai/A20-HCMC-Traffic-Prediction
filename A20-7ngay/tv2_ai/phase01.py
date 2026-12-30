"""Thử B0 và cây trong RAM trên fixture DK7.2. Không xuất model phát hành."""

from collections import defaultdict
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
from math import atan2, isfinite, tau
from pathlib import Path

from sklearn.tree import DecisionTreeRegressor

from shared import contract as dk
from verify import check as verify_dataset, rows
from tv2_ai.guards import read_json, text_id, timestamp, validate_request, validate_response

SAMPLE = Path(__file__).resolve().parents[1] / "sample"
KEYS = dk.feature_keys(dk.FEATURE_PROFILE)


def read_dataset(folder, *, fixture):
    """Kiểm bộ đầy đủ, chỉ chuyển các dòng train vào phần fit."""
    if not __debug__:
        raise RuntimeError("Không dùng python -O vì verify.py kiểm bằng assert")
    folder = Path(folder)
    manifest = read_json(folder / "manifest.json")
    if (not isinstance(manifest, dict) or manifest.get("fixture") is not fixture
            or manifest.get("source") != "synthetic"
            or manifest.get("schema") != dk.VERSION or dk.VERSION != "DK7.2"
            or manifest.get("feature_profile") != dk.FEATURE_PROFILE
            or dk.FEATURE_PROFILE != "geometry_core" or len(KEYS) != 8
            or not text_id(manifest.get("network_version"))):
        raise ValueError(f"Cần DK7.2 geometry_core, synthetic, network_version, fixture={fixture}")
    if not fixture and (manifest["network_version"] == "fixture-1"
                        or manifest.get("seed") in (None, "")):
        raise ValueError("Pilot cần seed và phiên bản mạng riêng")
    # verify.check xác minh schema, seq, nhóm, thứ tự split và liên kết mạng.
    with redirect_stdout(StringIO()):
        verify_dataset(folder)
    edges = {r["edge_id"]: r for r in rows(folder / "edges.csv", dk.EDGE_COLS)}
    if any(not text_id(k) for k in edges):
        raise ValueError("edge_id trống")
    train = []
    stages = ("train", "val", "cal", "test_time")
    starts, ends = {}, {}
    for r in rows(folder / "traversals.csv", dk.DATA_COLS):
        if not all(text_id(r[k]) for k in ("run_id", "pair_id", "route_id")):
            raise ValueError("ID trống trong traversals")
        dep, ent = timestamp(r["depart_at"]), timestamp(r["entered_at"])
        split = r["split"]
        if split in stages:
            end = ent + timedelta(seconds=float(r["travel_s"]))
            starts[split] = min(dep, starts.get(split, dep))
            ends[split] = max(end, ends.get(split, end))
        if split == "train":
            train.append(r)
    for a, b in zip(stages, stages[1:]):
        boundary = starts[b].replace(hour=0, minute=0, second=0, microsecond=0)
        if ends[a] > boundary:
            raise ValueError(f"Nhãn cuối {a} vượt ranh giới ngày của {b}")
    if {r["mode"] for r in train} != set(dk.MODES):
        raise ValueError("Thiếu một loại xe trong train")
    return edges, train


def read_fixture():
    return read_dataset(SAMPLE, fixture=True)


def vector(f):
    """Giữ duy nhất thứ tự do DK7.2 cung cấp cho cả fit và rollout."""
    if tuple(f) != KEYS:
        raise ValueError("Sai tên hoặc thứ tự geometry_core")
    return tuple(f[k] for k in KEYS)


def training_data(edges, train):
    x, y = [], []
    for r in train:
        edge = edges[r["edge_id"]]
        if edge["network_version"] != r["network_version"] or edge["edge_id"] != r["edge_id"]:
            raise ValueError("Sai liên kết cạnh hoặc phiên bản mạng")
        if r["split"] != "train" or edge["area"] != "A":
            raise ValueError("Chỉ fit train vùng A")
        f = dk.features(edge, r["mode"], r["entered_at"], profile=dk.FEATURE_PROFILE)
        t, h = float(r["travel_s"]), float(r["heavy_s"])
        if not (isfinite(t) and t > 0 and 0 <= h <= t):
            raise ValueError("Nhãn thời lượng sai")
        x.append(vector(f))
        y.append((t, h))
    return x, y


def hour_of_day(f):
    # Khôi phục giờ địa phương từ hai cột chu kỳ. Làm tròn về giây
    # trước khi chia giờ để 06:00:00 không thành 05:59:59 do làm tròn số thực.
    seconds = round(86400 * atan2(f["time_sin"], f["time_cos"]) / tau)
    return (seconds % 86400) // 3600


def fit_models(x, y):
    """B0 gộp theo xe/giờ và cây đa đầu ra đều dự báo số giây đi và ùn nặng trên mỗi mét."""
    totals = defaultdict(lambda: [0.0, 0.0, 0.0])
    rates = []
    for row, (t, h) in zip(x, y, strict=True):
        f = dict(zip(KEYS, row, strict=True))
        length, bike = f["length_m"], f["motorcycle"]
        rates.append((t / length, h / length))
        for key in ((bike, hour_of_day(f)), (bike, None)):
            sums = totals[key]
            sums[0] += length
            sums[1] += t
            sums[2] += h

    b0 = {key: (t / length, h / length) for key, (length, t, h) in totals.items()}
    tree = DecisionTreeRegressor(max_depth=6, min_samples_leaf=20, random_state=120)
    tree.fit(x, rates)

    def require_mode(f):
        if (f["motorcycle"], None) not in b0:
            raise ValueError("Không có dữ liệu train cho loại xe này")

    def baseline(f):
        vector(f)
        require_mode(f)
        bike = f["motorcycle"]
        key = (bike, hour_of_day(f))
        t, h = b0.get(key, b0[(bike, None)])
        return f["length_m"] * t, f["length_m"] * h

    def estimate_tree(f):
        row = vector(f)
        require_mode(f)
        t, h = tree.predict([row])[0]
        return f["length_m"] * t, f["length_m"] * h

    return {"B0": baseline, "tree": estimate_tree}


def run_fixture(request, estimate):
    validate_request(request)
    try:
        out = dk.rollout(request, estimate, source="fixture_model")
    except OverflowError as exc:
        raise ValueError("Dữ liệu vượt phạm vi thời gian hoặc số") from exc
    validate_response(request, out)
    return out
