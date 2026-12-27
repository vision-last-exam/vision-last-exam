"""Verify the saved answer and media against the run record, then repeat grading."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def main():
    log = json.loads((ROOT/"authoring/frontier.json").read_text(encoding="utf-8"))
    replay = log["diagnostic_replay"]
    assets = sorted((ROOT/"environment/assets").iterdir())
    assert [p.name for p in assets] == log["workspace_at_start"]
    assert {p.name: sha256(p.read_bytes()).hexdigest() for p in assets} == log["input_sha256"]
    for filename, key in (("instruction.md","instruction"), ("environment/Dockerfile","dockerfile"),
                          ("tests/gt.json","reference")):
        assert sha256((ROOT/filename).read_bytes()).hexdigest() == log[key+"_sha256"]
    assert sha256((ROOT/"tests/evaluate.py").read_bytes()).hexdigest() == replay["grader_sha256"]
    assert replay["continuous_score"] == log["score"]["correct_panels"] / 40
    answer = log["answer_utf8"].encode("utf-8")
    assert sha256(answer).hexdigest() == log["answer_sha256"]
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        (dest/"answer.json").write_bytes(answer)
        env = dict(os.environ, VLE_PYTHON=sys.executable,
                   VLE_WORKSPACE_DIR=str(dest), VLE_LOG_DIR=str(dest/"logs"))
        subprocess.run(["bash",str(ROOT/"tests/test.sh")], check=True, env=env, timeout=15)
        expected = dict(log["score"], continuous_score=replay["continuous_score"])
        assert json.loads((dest/"logs/report.json").read_bytes()) == expected
        assert int((dest/"logs/reward.txt").read_bytes()) == log["score"]["reward"]


if __name__ == "__main__":
    main()
