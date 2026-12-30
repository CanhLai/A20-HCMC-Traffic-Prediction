"""Check Git-tracked documentation and run V3 tests after demo.py setup."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "A20-7ngay"
WEB = APP / "mobile_demo/web"
PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def check_docs():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for required in ("ĐỠ KẸT TP.HCM", "NT120", "A20", "MSSV", "model-390.png",
                     "Decision Tree", "scripts/demo.py start", "scripts/demo.py run"):
        if required not in readme:
            raise ValueError(f"Missing README section: {required}")
    files = set(subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0"))
    for page in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
        doc = page.read_text(encoding="utf-8")
        if re.search(r"(?i)(?:file:///|sandbox:/|/workspace/|[a-z]:[\\])", doc):
            raise ValueError(f"Local reference in {page}")
        links = re.findall(r'\]\(([^)]+)\)|src="([^"]+)"', doc)
        for md, html in links:
            link = md or html
            if link.startswith(("https://", "http://", "#")):
                continue
            path = (page.parent / link.split("#")[0]).resolve().relative_to(ROOT)
            if path.as_posix() not in files:
                raise ValueError(f"Untracked or missing link: {page} -> {link}")
        print(page.name, len(links), "links checked")


def check():
    check_docs()
    env = dict(os.environ, PYTHONUTF8="1")
    for key in ("VIETMAP_API_KEY", "DK_BACKEND", "PYTHONPATH"):
        env.pop(key, None)
    for args in [
        "verify.py", "check_api.py", "check_train.py", "check_handoff.py",
        "sample/generated_10/verify_catalog.py", "check_api.py --model",
        "check_handoff.py --route sample/generated_10/S01.json --mode motorcycle --backend model",
        "check_handoff.py --route sample/generated_10/S06.json --mode passenger --backend model",
        *("-m unittest discover -s " + suite + " -v" for suite in
          ("tests", "tv1_data/tests", "tv2_ai -t .", "tv3_web/tests", "mobile_demo/tests")),
    ]:
        print(">", args, flush=True)
        subprocess.run([PY, *args.split()], cwd=APP, env=env, check=True)
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    subprocess.run([npm, "test", "--", "--run"], cwd=WEB, env=env, check=True)


if __name__ == "__main__":
    check()
