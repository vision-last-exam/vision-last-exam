"""Replay every locked submission against the task's exact on-disk grader."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TRIALS = ROOT/"authoring/trials"


def replay(prediction):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work/"answer.json").write_bytes(prediction.read_bytes())
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(work/"log"),
                   VLE_PYTHON=sys.executable, PYTHONDONTWRITEBYTECODE="1")
        subprocess.run(["bash", str(ROOT/"tests/test.sh")], cwd=work, env=env,
                       check=True, stdout=subprocess.DEVNULL)
        report = json.loads((work/"log/report.json").read_text())
        assert report["reward"] == int((work/"log/reward.txt").read_text())
        return report


if __name__ == "__main__":
    paths = sorted(TRIALS.glob("*.json"))
    if not paths:
        raise SystemExit("No submissions")
    for p in paths:
        report = replay(p)
        checks = report.get("per_query", {})
        hits = sum(r["passed"] for r in checks.values())
        misses = [k for k, row in checks.items() if not row["passed"]]
        print(p.stem, f"{hits}/{len(checks)} local", "reward", report["reward"], "misses", misses)
        if "joint_relative_error" in report:
            print("  joint relative error", round(report["joint_relative_error"], 6))
        for tag in misses:
            print(" ", tag, checks[tag])
