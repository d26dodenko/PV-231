"""Reproduce the negative CI cases in temporary copies of the lab."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import yaml


def demo(root, scenario):
    work = root / ".github/workflows/ci.yml"
    workflow = yaml.load(work.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    jobs = workflow["jobs"]
    if scenario in {"unit", "integration"}:
        folder = root / "tests" / scenario
        (folder / "test_demo_failure.py").write_text(
            "def test_demo_failure():\n    assert 105 == 100\n", encoding="utf-8"
        )
    elif scenario == "coverage":
        step = next(s for s in jobs["integration"]["steps"] if s.get("name", "").startswith("Integration tests"))
        step["run"] += " -k test_spin_writes_debit_payout_and_updated_balance"
    elif scenario == "security":
        fixture = {"errors": [], "results": [{
            "issue_severity": "HIGH",
            "test_id": "DEMO-HIGH",
            "filename": "synthetic-bandit-report",
            "line_number": 1,
        }]}
        (root / "demo-bandit.json").write_text(json.dumps(fixture), encoding="utf-8")
        step = next(s for s in jobs["security"]["steps"] if s.get("name") == "Bandit security gate")
        step["run"] += " --report demo-bandit.json"
    elif scenario == "e2e":
        step = next(s for s in jobs["e2e"]["steps"] if s.get("name") == "Playwright tests")
        step["run"] += " --runxfail"
    work.write_text(yaml.safe_dump(workflow, sort_keys=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=("unit", "integration", "coverage", "security", "e2e"))
    parser.add_argument("--evidence", type=Path, help="Copy generated reports to this directory")
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="casino-ci-demo-") as directory:
        root = Path(directory) / "lab"
        shutil.copytree(source, root, ignore=shutil.ignore_patterns(
            ".git", ".venv", "__pycache__", "artifacts", "dist", "evidence",
            ".pytest_cache", ".ruff_cache", ".coverage", "test-results",
        ))
        demo(root, args.scenario)
        print(f"CI demo: {args.scenario}", flush=True)
        result = subprocess.run(
            [sys.executable, "ci/local_ci.py"], cwd=root,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        if (root / "dist/casino.zip").exists():
            raise SystemExit("Unexpected build package in a negative scenario")
        if args.evidence:
            for name in ("artifacts", "demo-bandit.json"):
                path = root / name
                if path.is_dir():
                    shutil.copytree(path, args.evidence / name, dirs_exist_ok=True)
                elif path.is_file():
                    args.evidence.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, args.evidence)
        return result.returncode


if __name__ == "__main__":
    sys.exit(main())
