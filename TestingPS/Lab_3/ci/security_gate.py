import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, help="Read an existing Bandit JSON report")
    args = parser.parse_args()
    report = args.report
    if report is None:
        report = Path("artifacts/bandit.json")
        report.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [sys.executable, "-m", "bandit", "-r", "app/apps", "app/casino",
             "-f", "json", "-o", str(report), "--exit-zero"],
            check=True,
        )

    data = json.loads(report.read_text(encoding="utf-8"))
    if data["errors"]:
        print(f"SECURITY GATE FAILED: Bandit scan errors: {data['errors']}")
        return 2

    blocking = [issue for issue in data["results"] if issue["issue_severity"] == "HIGH"]
    for issue in blocking:
        print(f"HIGH {issue['test_id']}: {issue['filename']}:{issue['line_number']}")
    if blocking:
        print(f"SECURITY GATE FAILED: {len(blocking)} blocking HIGH finding(s)")
        return 1

    print(f"SECURITY GATE PASSED: no HIGH findings ({len(data['results'])} total findings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
