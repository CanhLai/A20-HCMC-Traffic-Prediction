"""Trusted local, data-only decision tree. No pickle, training data or route lookup."""
from functools import lru_cache
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from struct import pack, unpack

from shared import contract as dk
from tv2_ai.guards import validate_request, validate_response, number, read_json

ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
VERSION = "dk72-demo-tree-v1"
ORDER = dk.feature_keys(dk.FEATURE_PROFILE)


class ModelError(RuntimeError):
    """Safe to map to an unavailable response at the HTTP boundary."""


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def vector(f):
    if tuple(f) != ORDER or not all(map(isfinite, f.values())):
        raise ValueError("Invalid geometry_core vector")
    return tuple(f.values())


def validate_tree(nodes):
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 4095:
        raise ModelError("Invalid node count")
    pending = [(0, 0)]
    seen = set()
    while pending:
        i, depth = pending.pop()
        if type(i) is not int or not 0 <= i < len(nodes) or i in seen or depth > 11:
            raise ModelError("Broken tree topology")
        seen.add(i)
        node = nodes[i]
        if not isinstance(node, list) or not all(map(number, node)):
            raise ModelError("Invalid tree values")
        if len(node) == 2:
            t, h = node
            if not (t > 0 and 0 <= h <= t):
                raise ModelError("Invalid leaf rates")
        elif len(node) == 4 and type(node[0]) is int and 0 <= node[0] < len(ORDER):
            pending.extend((child, depth + 1) for child in node[2:])
        else:
            raise ModelError("Malformed split")
    if len(seen) != len(nodes):
        raise ModelError("Unreachable nodes")


def rates(nodes, x):
    # sklearn's tree applies thresholds to float32 input, double thresholds.
    values = unpack("8f", pack("8f", *x))
    node = nodes[0]
    while len(node) == 4:
        column, threshold, left, right = node
        node = nodes[left if values[column] <= threshold else right]
    return node


def estimate(nodes, f):
    t, h = rates(nodes, vector(f))
    return t * f["length_m"], h * f["length_m"]


@lru_cache(maxsize=2)
def _load(folder, fingerprints):
    meta = read_json(folder / "metadata.json")
    content = (folder / "tree.json").read_bytes()
    if sha256(content).hexdigest() != meta["artifact_sha256"]:
        raise ModelError("Artifact checksum mismatch")
    tree = json.loads(content)
    expected = dict(schema=dk.VERSION, feature_profile=dk.FEATURE_PROFILE, feature_order=list(ORDER),
                    model_version=VERSION, model_class="DecisionTreeRegressor", source="synthetic",
                    network_version="a20-synthetic-10-v1", simulator_version="demo-flow-1")
    if (any(meta.get(k) != v for k, v in expected.items())
            or tree["metadata"] != {k: v for k, v in meta.items() if k != "artifact_sha256"}
            or len(meta["development_sha256"]) != 64 or not meta["training_commit"]
            or not meta["validation"]["edge"]["tree"]):
        raise ModelError("Model metadata mismatch")
    validate_tree(tree["nodes"])
    return tree["nodes"]


def load_model():
    try:
        stats = [(ARTIFACTS / name).stat() for name in ("metadata.json", "tree.json")]
        return _load(ARTIFACTS, tuple((s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) for s in stats))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ModelError("Missing, unreadable or incompatible local model") from exc


def predict(request):
    validate_request(request)
    nodes = load_model()
    result = dk.rollout(request, lambda f: estimate(nodes, f), source="synthetic")
    validate_response(request, result, expected_source="synthetic")
    return result
