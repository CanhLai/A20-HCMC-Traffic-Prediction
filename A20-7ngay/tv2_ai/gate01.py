"""Nghiệm thu kỹ thuật từng đầu vào, không tự phê duyệt Gate 01."""

import argparse
import json
import traceback
from hashlib import sha256
from pathlib import Path

from shared import contract as dk
from tv2_ai.check_phase01 import check_request, mask, probe_request
from tv2_ai.guards import read_json
from tv2_ai.phase01 import KEYS, SAMPLE, fit_models, read_dataset, read_fixture, training_data

INPUT_ERRORS = (OSError, AssertionError, ValueError, KeyError, TypeError, ArithmeticError, RuntimeError)


def digest(path):
    with path.open("rb") as stream:
        hash_ = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hash_.update(block)
        return hash_.hexdigest()


def checked_matrix(edges, train):
    x, y = training_data(edges, train)
    if training_data(mask(edges), train) != (x, y):
        raise ValueError("X/Y thay đổi khi xóa optional tags")
    return x, y


def inspect_pilot(folder, fixture_xy):
    files = ("manifest.json", "edges.csv", "traversals.csv")
    missing = [f for f in files if not (folder / f).is_file()]
    if missing:
        raise ValueError("Thiếu " + ", ".join(missing))
    edges, train = read_dataset(folder, fixture=False)
    x, y = checked_matrix(edges, train)
    if (x, y) == fixture_xy:
        raise ValueError("X/Y train trùng nguyên fixture, cần kiểm tra lại nguồn")
    col = KEYS.index("length_m")
    lengths = [r[col] for r in x]
    summary = dict(train_rows=len(train), edges=len(edges),
                   train_modes=sorted({r["mode"] for r in train}),
                   coverage=dk.optional_coverage(edges), train_length_m=[min(lengths), max(lengths)],
                   sha256={f: digest(folder / f) for f in files},
                   review="Đối chiếu nguồn, cấu hình, quy tắc heavy_s và đơn vị với TV1.")
    return summary, x


def inspect_probe(path, mode, models, reference_x, reference_name):
    raw = read_json(path)
    req = probe_request(raw, mode)
    known = read_json(SAMPLE / "route_geometry_fixture.json")["routes"]
    if any(r["geometry"]["coordinates"] == f["geometry"]["coordinates"]
           for r in raw["routes"] for f in known):
        raise ValueError("Hình học trùng nguyên tuyến fixture, cần kiểm tra nguồn")
    # So sánh các đầu vào thực sự được truyền vào mô hình. Không ghi tọa độ vào log.
    limits = [(min(r[i] for r in reference_x), max(r[i] for r in reference_x))
              for i in range(len(KEYS))]
    counts = {}

    def observe(name, model):
        stats = counts[name] = dict(feature_rows=0, outside_train=dict.fromkeys(KEYS, 0))

        def traced(f):
            stats["feature_rows"] += 1
            for key, (lo, hi) in zip(KEYS, limits):
                stats["outside_train"][key] += int(not lo <= f[key] <= hi)
            return model(f)

        return traced

    summary = check_request(req, models, observe=observe)
    summary.update(sha256=digest(path), source_kind=raw["source_kind"],
                   range_reference=reference_name, routing_legality_checked=False)
    for name, stats in counts.items():
        summary["models"][name].update(stats)
    # Ngưỡng tuyệt đối 50 m có thể che lỗi km/m trên tuyến ngắn.
    summary["distance_review"] = []
    for route, normalized in zip(raw["routes"], req["routes"], strict=True):
        reported = route.get("distance_m")
        length = sum(req["edges"][k]["length_m"] for k in normalized["edge_ids"])
        if reported is None:
            summary["distance_review"].append("Thiếu distance_m để kiểm độc lập")
        elif abs(length - reported) > 0.15 * reported:
            summary["distance_review"].append("Lệch trên 15% trong dung sai 50 m, kiểm đơn vị")
    summary["review"] = "Đối chiếu quyền dùng, chiều đường, cấm rẽ, nguồn và bằng chứng xe."
    return summary


def failure(exc):
    detail = str(exc)
    if isinstance(exc, AssertionError):
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        detail = f"{Path(frame.filename).name}:{frame.lineno} {frame.line} {detail}"
    return dict(status="FAIL", reason=f"{type(exc).__name__} {detail}")


def run(pilot, motorcycle, passenger):
    checks = {}
    result = dict(scope="PASS_CONTRACT_ONLY", fit_source="fixture", schema=dk.VERSION,
                  feature_order=KEYS, checks=checks, gate="GATE01_BLOCKED",
                  reason="Thiếu minh chứng hoặc chưa có người duyệt nguồn, UI và quyền đi.")
    try:
        xy = checked_matrix(*read_fixture())
        models = fit_models(*xy)
        reference, name = xy[0], "fixture"
    except INPUT_ERRORS as exc:
        result.update(scope="FAIL", status="FAIL", fixture=failure(exc))
        return result
    try:
        stats, reference = inspect_pilot(pilot, xy)
        name = "pilot"
        checks["pilot"] = dict(status="PASS", **stats)
    except INPUT_ERRORS as exc:
        checks["pilot"] = failure(exc)
    for mode, path in [("motorcycle", motorcycle), ("passenger", passenger)]:
        try:
            stats = inspect_probe(path, mode, models, reference, name)
            checks[mode] = dict(status="PASS", **stats)
        except INPUT_ERRORS as exc:
            checks[mode] = failure(exc)
    ok = all(item["status"] == "PASS" for item in checks.values())
    result["status"] = "PASS" if ok else "FAIL"
    if not ok:
        result["scope"] = "TECHNICAL_CHECKS_ONLY"
    else:
        result["reason"] = "Đủ kiểm tra kỹ thuật. Lai cần duyệt bằng chứng độc lập và UI."
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, default=Path("tv1_data/pilot"))
    for mode in dk.MODES:
        parser.add_argument("--" + mode, type=Path, default=Path(f"tv3_web/route_probe_{mode}.json"))
    parser.add_argument("--out", type=Path, help="Ghi thêm JSON vào tệp mới")
    args = parser.parse_args()
    result = run(args.pilot, args.motorcycle, args.passenger)
    data = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        try:
            with args.out.open("x", encoding="utf-8") as stream:
                stream.write(data + "\n")
        except FileExistsError:
            parser.error("Tệp --out đã có, hãy chọn tên mới để giữ bằng chứng cũ")
    print(data)
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
