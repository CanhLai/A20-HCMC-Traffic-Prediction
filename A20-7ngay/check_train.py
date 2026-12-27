"""TEST ONLY: training on synthetic fixture to verify integration. Not HCMC quality."""
import csv
import json
from pathlib import Path
from shared.contract import features, rollout, feature_keys


def read_sample(name):
    with (Path(__file__).resolve().parent/"sample"/name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def train_fixture():
    try:
        from sklearn.ensemble import RandomForestRegressor
    except ImportError:
        raise RuntimeError("Cần cài scikit-learn để chạy thử mô hình fixture")
    edges = {e["edge_id"]: e for e in read_sample("edges.csv")}
    train = [r for r in read_sample("traversals.csv") if r["split"] == "train"]
    X = [[features(edges[r["edge_id"]], r["mode"], r["entered_at"])[k]
          for k in feature_keys()] for r in train]
    Y = [[float(r[k]) for k in ("travel_s", "heavy_s")] for r in train]
    reg = RandomForestRegressor(n_estimators=8, max_depth=6, random_state=120,
                                n_jobs=1).fit(X, Y)
    def estimate(f):
        return reg.predict([[f[k] for k in feature_keys()]])[0]
    return estimate


if __name__ == "__main__":
    estimate = train_fixture()
    req = json.loads((Path(__file__).resolve().parent/"sample"/"request.json").read_text(encoding="utf-8"))
    out = rollout(req, estimate, source="fixture_model")
    assert len(out["results"]) == 6
    print("OK 5.040 dòng train fixture -> 6 kết quả. Chỉ test ghép, không báo cáo sai số thực tế.")
