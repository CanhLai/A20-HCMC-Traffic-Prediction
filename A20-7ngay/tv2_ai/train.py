"""Train one pre-specified joint rate tree and export only numeric nodes, never pickle."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

import numpy as np
import sklearn
from sklearn.tree import DecisionTreeRegressor

from shared import contract as dk
from tv2_ai.development import load_data
from tv2_ai.evaluate import evaluate
from tv2_ai.predictor import ARTIFACTS, ORDER, VERSION, encode, rates, validate_tree

PARAMS = dict(max_depth=10, min_samples_leaf=60, random_state=120)


def fit(parts):
    x, y, _ = parts["train"]
    reg = DecisionTreeRegressor(**PARAMS).fit(x, y / x[:, :1])
    tree = reg.tree_
    nodes = []
    for i in range(tree.node_count):
        if tree.children_left[i] == -1:
            nodes.append(tree.value[i, :, 0].tolist())
        else:
            nodes.append([int(tree.feature[i]), float(tree.threshold[i]),
                          int(tree.children_left[i]), int(tree.children_right[i])])
    validate_tree(nodes)
    for split in ("train", "val"):
        rows = parts[split][0]
        np.testing.assert_array_equal(reg.predict(rows), [rates(nodes, row) for row in rows])
    return nodes


def train(root, output):
    m, edges, parts = load_data(root)
    nodes = fit(parts)
    report = evaluate(edges, parts, nodes)
    x = parts["train"][0]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, text=True).strip()
    meta = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE, feature_order=list(ORDER),
                model_version=VERSION, source="synthetic", network_version=m["network_version"],
                simulator_version=m["simulator_version"], seed=m["seed"], model_class="DecisionTreeRegressor",
                hyperparameters=PARAMS, training_commit=revision, train_rows=len(x),
                development_sha256=m["sha256"]["development.csv"], edges_sha256=m["sha256"]["edges.csv"],
                python=platform.python_version(), sklearn=sklearn.__version__, numpy=np.__version__,
                training_range={k: [float(min(v)), float(max(v))] for k, v in zip(ORDER, x.T)},
                output="joint travel_s/m, heavy_s/m", validation=report, node_count=len(nodes))
    output.mkdir(parents=True, exist_ok=True)
    payload = encode(dict(metadata=meta, nodes=nodes))
    meta["artifact_sha256"] = sha256(payload).hexdigest()
    for name, content in (("tree.json", payload), ("metadata.json", encode(meta))):
        tmp = output / (name + ".tmp")
        tmp.write_bytes(content)
        tmp.replace(output/name)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ARTIFACTS)
    args = ap.parse_args()
    train(args.data, args.out)
