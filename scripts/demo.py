"""Prepare or run the V3 demo from a Git checkout using Python 3.12."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "A20-7ngay"
WEB = APP / "mobile_demo/web"
ART = APP / "tv2_ai/artifacts"
PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REFERENCE = APP / "handoff/phase02_evidence/metadata.json"


def command(*args, cwd=APP):
    print(">", *args, flush=True)
    subprocess.run(args, cwd=cwd, check=True)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_artifact(folder):
    reference = read(REFERENCE)
    meta = read(folder / "metadata.json")
    tree = (folder / "tree.json").read_bytes()
    if sha256(tree).hexdigest() != meta["artifact_sha256"]:
        raise SystemExit("Invalid model SHA-256")
    for key in ("development_sha256", "edges_sha256", "model_version", "schema",
                "feature_profile", "feature_order", "source", "simulator_version",
                "network_version", "train_rows", "hyperparameters", "seed"):
        if meta[key] != reference[key]:
            raise SystemExit(f"Unexpected metadata: {key}")
    print("Model SHA-256", meta["artifact_sha256"], flush=True)
    if meta["validation"] != reference["validation"]:
        print("WARNING: validation differs from Phase 02. Review metadata before reporting.")


def setup():
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm or not shutil.which("git"):
        raise SystemExit("Install Git and Node.js with npm first")
    command("git", "rev-parse", "--verify", "HEAD")
    if not PY.exists():
        command(sys.executable, "-m", "venv", ROOT / ".venv")
    command(PY, "-m", "pip", "install", "-r", ROOT / "requirements.txt")
    command(PY, "-m", "pip", "check")
    with TemporaryDirectory(dir=APP) as tmp:
        data = Path(tmp) / "development"
        output = Path(tmp) / "model"
        command(PY, "-m", "tv1_data.demo_release", "--development-only",
                "--seed", "120", "--out", data)
        manifest = read(data / "manifest.json")
        if (manifest["counts"]["by_split"] != {"train": 109480, "val": 54740, "cal": 54740}
                or (data / "traversals.csv").exists()):
            raise SystemExit("Unexpected splits")
        command(PY, "-m", "tv2_ai.train", "--data", data, "--out", output)
        check_artifact(output)
        command(npm, "ci", "--prefer-offline", "--no-audit", "--no-fund", cwd=WEB)
        command(npm, "run", "build", cwd=WEB)
        ART.mkdir(exist_ok=True)
        for name in ("tree.json", "metadata.json"):
            (output / name).replace(ART / name)
    command(PY, "check_api.py", "--model")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["setup", "run", "start"])
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        parser.error("Use Python 3.12")
    os.environ.update(PYTHONUTF8="1", PYTHONNOUSERSITE="1")
    os.environ.pop("PYTHONPATH", None)
    if args.action in ("start", "setup"):
        setup()
    if args.action in ("start", "run"):
        if not (PY.is_file() and (ART / "tree.json").is_file()
                and (ART / "metadata.json").is_file() and (WEB / "dist/index.html").is_file()):
            parser.error("Run scripts/demo.py setup first")
        check_artifact(ART)
        os.environ["DK_BACKEND"] = "model"
        command(PY, "-m", "mobile_demo.api.m1_server", "--host", "127.0.0.1",
                "--port", str(args.port))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
