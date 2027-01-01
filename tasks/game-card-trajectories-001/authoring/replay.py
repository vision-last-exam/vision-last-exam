"""Regrade frozen blind submissions with the task verifier. No network calls."""

from pathlib import Path
import json
import sys
import tempfile
import hashlib
import subprocess

TASK = Path(__file__).resolve().parents[1]
RUNS = TASK / "authoring/blind"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(root):
    evidence = json.loads((RUNS / "runs.json").read_text())
    assert evidence["prompt_sha256"] == sha(TASK / "instruction.md")
    assert evidence["assets"] == {
        f.name: sha(f) for f in (TASK / "environment/assets").iterdir()
    }
    trials = dict(evidence["trials"])
    trials["independent"] = dict(
        positions=32,
        complete=8,
        signed=152,
        reward=1,
        valid=True,
        answer_sha256="5e103ab93288e6dbbec30fb83739fa84c8dea1a85964ef7ecd9b5e31f995effe",
    )
    for name, record in trials.items():
        src = RUNS / name
        pred = src / "answer.json"
        assert (sha(pred) if pred.exists() else None) == record["answer_sha256"]
        files = ["reward.txt", "report.json"]
        subprocess.run(
            [
                sys.executable,
                "-I",
                TASK / "tests/evaluate.py",
                pred,
                TASK / "tests/gt.json",
                *(root / k for k in files),
            ],
            check=True,
        )
        assert all((root / k).read_bytes() == (src / k).read_bytes() for k in files)
        report = json.loads((root / "report.json").read_text())
        assert (
            report["correct_cards"] == record["positions"]
            and report["correct_takes"] == record["complete"]
            and report["correct_order"] == record["signed"]
        )
        assert (
            report["reward"] == record["reward"]
            and report["valid_format"] == record["valid"]
        )
        print(
            name,
            record["positions"],
            record["signed"],
            record["complete"],
            record["reward"],
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
