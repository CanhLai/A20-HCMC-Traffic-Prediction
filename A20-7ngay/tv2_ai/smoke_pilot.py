"""TV1 → TV2, Phase 01. Kiểm gói phát triển, fit thử trong RAM, không xuất model."""

import argparse
from collections import Counter, defaultdict
from datetime import timedelta
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from shared import contract as dk
from tv2_ai.check_phase01 import mask
from tv2_ai.guards import read_json, timestamp, validate_request, validate_response
from tv2_ai.phase01 import KEYS, fit_models, training_data
from verify import rows


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_development(folder):
    """Chỉ cần manifest, edges và development. Không mở traversals hoặc nhãn giữ lại."""
    if not __debug__:
        raise RuntimeError("Không dùng -O vì verify.rows dùng assert")
    m = read_json(folder / "manifest.json")
    require(m["schema"] == dk.VERSION == "DK7.2" and m["fixture"] is False
            and m["source"] == "synthetic" and m["size"] == "pilot"
            and m["feature_profile"] == dk.FEATURE_PROFILE == "geometry_core"
            and tuple(m["feature_order"]) == KEYS and len(KEYS) == 8, "Sai manifest pilot")
    version = m["network_version"]
    require(version and version != "fixture-1", "Sai network_version")
    for name in ("edges.csv", "development.csv"):
        require(sha256((folder / name).read_bytes()).hexdigest() == m["sha256"][name],
                f"SHA-256 không khớp {name}")
    edges = {}
    for e in rows(folder / "edges.csv", dk.EDGE_COLS):
        require(e["network_version"] == version and e["edge_id"] and e["edge_id"] not in edges,
                "Sai mạng hoặc trùng cạnh")
        edges[e["edge_id"]] = e
    dev = list(rows(folder / "development.csv", dk.DATA_COLS))
    splits = ("train", "val", "cal")
    counts = Counter(r["split"] for r in dev)
    require(set(counts) == set(splits) and all(counts[k] == m["counts"]["by_split"][k]
                                              for k in splits), "Sai split hoặc số hàng phát triển")
    groups, pairs, runs, starts, ends = defaultdict(list), {}, {}, {}, {}
    for r in dev:
        s, pair, run = r["split"], r["pair_id"], r["run_id"]
        dep, ent = timestamp(r["depart_at"]), timestamp(r["entered_at"])
        e = edges[r["edge_id"]]
        require(e["area"] == "A" and r["network_version"] == version and r["mode"] in dk.MODES,
                "Sai vùng, mạng hoặc mode")
        key = (s, run, r["mode"], dep)
        require(runs.setdefault(run, s) == s and pairs.setdefault(pair, key) == key,
                "Trùng run hoặc pair giữa các tập")
        require(dep.date().isoformat() in m["time_windows"][s], "Ngày ngoài cửa sổ")
        starts[s] = min(starts.get(s, dep), dep)
        t, h = float(r["travel_s"]), float(r["heavy_s"])
        require(0 < t < float("inf") and 0 <= h <= t, "Sai nhãn")
        end = ent + timedelta(seconds=t)
        ends[s] = max(ends.get(s, end), end)
        trip = groups[pair, r["route_id"]]
        require(int(r["seq"]) == len(trip) and ent == (trip[-1][1] if trip else dep),
                "Sai seq hoặc đồng hồ pilot TV1")
        trip.append((r["edge_id"], end))
    for a, b in zip(splits, splits[1:]):
        require(ends[a] <= starts[b].replace(hour=0, minute=0, second=0, microsecond=0),
                "Nhãn lấn sang ngày kế tiếp")
    # Chỉ chuyển mã cạnh theo thứ tự. Không đưa đồng hồ lịch sử vào dự báo.
    routes = defaultdict(list)
    for (pair, rid), trip in groups.items():
        if pairs[pair][0] == "val":
            routes[pair].append(dict(route_id=rid, edge_ids=[eid for eid, _ in trip]))
    requests = []
    for pair, candidates in routes.items():
        _, _, mode, dep = pairs[pair]
        used = {eid: edges[eid] for r in candidates for eid in r["edge_ids"]}
        requests.append(dict(schema=dk.VERSION, network_version=version, mode=mode,
                             feature_profile=dk.FEATURE_PROFILE, reference="R0",
                             as_of=dep.isoformat(), edges=used, routes=candidates))
    train = [r for r in dev if r["split"] == "train"]
    require({r["mode"] for r in train} == {q["mode"] for q in requests} == set(dk.MODES),
            "Thiếu xe trong train hoặc val")
    return edges, train, requests, counts


def run_models(xy, requests):
    result = {}
    for name, model in fit_models(*xy).items():
        responses = []
        for req in requests:
            validate_request(req)
            out = dk.rollout(req, model, source="synthetic")
            validate_response(req, out, expected_source="synthetic")
            responses.append(out)
        packed = json.dumps(responses, allow_nan=False, sort_keys=True).encode()
        result[name] = dict(rows=sum(len(o["results"]) for o in responses),
                            response_sha256=sha256(packed).hexdigest())
    return result


def smoke(folder):
    edges, train, requests, counts = load_development(folder)
    x, y = training_data(edges, train)
    stripped = training_data(mask(edges), train)
    require(stripped == (x, y), "Optional tags làm thay đổi X/Y")
    require(all(len(r) == len(KEYS) for r in x), "Sai kích thước X")
    # Đổi ID và nhãn trên bản sao, giữ giờ vào cạnh lịch sử.
    changed = [dict(r, pair_id="other", run_id="other", route_id="other",
                    edge_id="new-" + r["edge_id"], travel_s=11, heavy_s=0) for r in train]
    renamed = {"new-" + k: dict(v, edge_id="new-" + k) for k, v in edges.items()}
    require(training_data(renamed, changed)[0] == x, "ID hoặc nhãn ảnh hưởng X")
    original = run_models((x, y), requests)
    masked = [dict(q, edges=mask(q["edges"])) for q in requests]
    require(original == run_models(stripped, masked), "Fit lại hoặc xóa tag làm đổi phản hồi")
    lengths = [r[KEYS.index("length_m")] for r in x]
    return dict(status="PASS_SYNTHETIC_PILOT_SMOKE", scope="Phase 01, RAM only",
                network_version=train[0]["network_version"], feature_order=KEYS,
                train_shape=[len(x), len(KEYS)], label_shape=[len(y), 2],
                train_edges=len({r["edge_id"] for r in train}),
                train_length_m=[min(lengths), median(lengths), max(lengths)],
                development_counts=counts, val_requests=Counter(q["mode"] for q in requests),
                models=original, id_label_invariance=True, repeated_fit_without_tags_equal=True,
                test_labels_used=False, real_routes_checked=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path("tv1_data/pilot"))
    print(json.dumps(smoke(parser.parse_args().folder), indent=2, allow_nan=False))
