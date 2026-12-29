"""Measure support on model rollout features without inspecting holdout labels."""
from collections import Counter
from datetime import timedelta
import json
from pathlib import Path

from shared import contract as dk
from shared.route_adapter import build_request
from tv2_ai.guards import read_json
from tv2_ai.predictor import ARTIFACTS, ORDER, estimate, load_model, predict


def inspect():
    limits = read_json(ARTIFACTS/"metadata.json")["training_range"]
    scenarios = Path(__file__).resolve().parents[1] / "sample/generated_10"
    nodes = load_model()
    out = {}
    for i in range(1, 11):
        key = f"S{i:02}"
        raw = read_json(scenarios / f"{key}.json")
        n, out_rows, out_cols = 0, 0, Counter({k: 0 for k in ORDER})

        def observe(f):
            nonlocal n, out_rows
            n += 1
            bad = [k for k in ORDER if not limits[k][0] <= f[k] <= limits[k][1]]
            out_cols.update(bad)
            out_rows += int(bool(bad))
            return estimate(nodes, f)

        start = dk.when("2026-12-21T00:00:00+07:00")
        for mode in dk.MODES:
            for hour in range(168):
                req = build_request(raw, mode=mode, as_of=(start + timedelta(hours=hour)).isoformat())
                result = dk.rollout(req, observe)
                if len(result["results"]) != 3 or result != predict(req):
                    raise ValueError(key)
        out[key] = dict(n=n, out_rows=out_rows, outside=out_cols)
    return dict(range=limits, scenarios=out, n=sum(v["n"] for v in out.values()),
                out_rows=sum(v["out_rows"] for v in out.values()))


if __name__ == "__main__":
    report = inspect()
    (ARTIFACTS/"coverage.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
