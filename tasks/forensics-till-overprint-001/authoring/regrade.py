"""Regrade the submitted evidence without editing any task input."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TASK = HERE.parent


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def run():
    assets = TASK / "environment" / "assets"
    files = {"instruction.md": digest(TASK / "instruction.md")}
    files.update({p.relative_to(assets).as_posix(): digest(p)
                  for p in assets.rglob("*") if p.is_file()})
    assert files == load(HERE / "manifest.json")
    logs = load(HERE / "runs.json")
    visual = logs["visual"]
    assert digest(HERE / "manifest.json") == visual["manifest_sha256"]
    assert digest(TASK / "tests" / "gt.json") == visual["gt_sha256"]
    evaluator = TASK / "tests" / "evaluate.py"
    assert digest(evaluator) == visual["evaluator_sha256"]
    for kind, trial in logs.items():
        answer = HERE / trial["answer_file"]
        assert digest(answer) == trial["answer_sha256"]
        with tempfile.TemporaryDirectory() as raw:
            temp = Path(raw)
            (temp / "answer.json").write_bytes(answer.read_bytes())
            env = dict(os.environ, VLE_WORKSPACE_DIR=raw, VLE_LOG_DIR=raw)
            subprocess.run([sys.executable, str(evaluator)], check=True, env=env)
            result = float((temp / "reward.txt").read_text().strip())
            assert result == trial["reward"]
            print(kind, load(temp / "report.json"))


if __name__ == "__main__":
    run()
