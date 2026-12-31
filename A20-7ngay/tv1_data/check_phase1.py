"""Run Phase 1 checks and retain actual commands, exits, logs and code hashes."""
import argparse
import importlib.util
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from tv1_data.generate import HERE, digest, save_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-commit", required=True)
    args = parser.parse_args()
    root = HERE.parent
    evidence = HERE / "evidence"
    evidence.mkdir(exist_ok=True)
    commands = [
        ["verify.py"], ["check_api.py"], ["check_handoff.py"],
        ["-m", "unittest", "discover", "-s", "tests", "-v"],
        ["-m", "tv1_data.generate", "--seed", "120", "--out", "tv1_data/pilot"],
        ["verify.py", "tv1_data/pilot"],
        ["-m", "tv1_data.qa", "tv1_data/pilot", "--out", "tv1_data/evidence/pilot_qa.json"],
        # Pilot checks remain usable before the V3 environment and artifacts exist.
        ["-m", "unittest", "tv1_data.tests.test_data", "tv1_data.tests.test_release_eda", "-v"],
        ["-m", "tv1_data.audit_probe", "--route", "sample/route_geometry_fixture.json",
         "--out", "tv1_data/evidence/fixture_optional_coverage.json"],
    ]
    sklearn_available = importlib.util.find_spec("sklearn") is not None
    if sklearn_available:
        commands += [["check_train.py"], ["check_handoff.py", "--backend", "fixture_model"]]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    results = []
    for i, command in enumerate(commands, 1):
        completed = subprocess.run([sys.executable, *command], cwd=root, env=env,
                                   capture_output=True, text=True, encoding="utf-8", errors="replace")
        name = f"check_{i:02d}.txt"
        display = "python " + " ".join(command)
        (evidence / name).write_text(f"$ {display}\nexit_code={completed.returncode}\n\n"
                                    + completed.stdout + completed.stderr, encoding="utf-8")
        results.append(dict(command=display, exit_code=completed.returncode, log=name))
        print(f"{'PASS' if completed.returncode == 0 else 'FAIL'} {display}", flush=True)
    passed = all(r["exit_code"] == 0 for r in results)
    save_json(evidence / "checks.json", dict(
        checked_at=datetime.now(timezone(timedelta(hours=7))).isoformat(),
        base_commit=args.base_commit, working_tree="Uncommitted DK7.2 starter + TV1 changes; hashes below identify tested source",
        python=platform.python_version(), checks=results,
        optional_fixture_model="RUN" if sklearn_available else "SKIPPED: sklearn not installed in this interpreter",
        data_checks="PASS" if passed else "FAIL", gate01="BLOCKED_PENDING_REAL_PROBES_AND_TEAM_SIGNOFF",
        code_sha256={str(p.relative_to(root)).replace('\\', '/'): digest(p)
                     for p in sorted(root.rglob("*.py")) if "__pycache__" not in p.parts}))
    if passed:
        # Small auditable metadata is kept in Git; holdout rows stay in ignored pilot/.
        (evidence / "pilot_manifest.json").write_bytes((HERE / "pilot/manifest.json").read_bytes())
        (evidence / "examples.csv").write_bytes((HERE / "pilot/examples.csv").read_bytes())
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
