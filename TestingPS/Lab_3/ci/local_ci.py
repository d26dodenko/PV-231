"""Run the Python steps from this lab's workflow with installed dependencies."""
import os
from pathlib import Path
import shlex
import subprocess
import sys

import yaml


def main():
    root = Path(__file__).resolve().parents[1]
    workflow = root / ".github/workflows/ci.yml"
    jobs = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]
    statuses = {}
    print("Casino CI  |  local run (workflow commands + needs)", flush=True)
    for job, spec in jobs.items():
        needs = spec.get("needs", [])
        if isinstance(needs, str):
            needs = [needs]
        if any(statuses[need] != "success" for need in needs):
            statuses[job] = "skipped"
            continue

        statuses[job] = "success"
        for step in spec["steps"]:
            command = step.get("run")
            if not command or step["name"] in {"Install dependencies", "Install Chromium"}:
                continue
            executable, *args = shlex.split(command)
            if executable != "python":
                raise ValueError(f"Unsupported local step: {command}")
            print(f"\n[{job}] {step['name']}", flush=True)
            result = subprocess.run(
                [sys.executable, *args], cwd=root,
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
            if result.returncode:
                statuses[job] = "failure"
                print(f"[{job}] exit code {result.returncode}", flush=True)
                break

    print("\nJOB             STATUS", flush=True)
    for job, status in statuses.items():
        print(f"{job:<16}{status}", flush=True)
    return int(any(status == "failure" for status in statuses.values()))


if __name__ == "__main__":
    sys.exit(main())
