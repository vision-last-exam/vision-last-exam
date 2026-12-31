"""Independently rescore the submitted blind predictions and check file hashes."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "authoring/blind"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    runs = read(B / "runs.json")
    harbor = read(ROOT / "authoring/harbor.json")
    assert runs["prompt_hash"] == sha(ROOT / "instruction.md")
    assert runs["assets"] == harbor["independent_network_none_input_hashes"]
    assert runs["assets"] == {
        f.name: sha(f) for f in (ROOT / "environment/assets").iterdir()
    }
    for name, digest in harbor["task_files_sha256"].items():
        assert sha(ROOT / name) == digest, name
    for record in harbor["jobs"]:
        is_oracle = record["agent"] == "oracle"
        assert record["mean"] == int(is_oracle)
        assert record["n_errored_trials"] == record["n_retries"] == 0
        if is_oracle:
            assert (
                sha(ROOT / "authoring/tube_estimator.json") == record["report_sha256"]
            )
    for name, trial in runs["trials"].items():
        pred = B / name / "answer.json"
        assert (sha(pred) if pred.is_file() else None) == trial["digest"]
        with TemporaryDirectory() as tmp:
            score = Path(tmp) / "reward.txt"
            report = Path(tmp) / "report.json"
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    ROOT / "tests/evaluate.py",
                    pred,
                    ROOT / "tests/gt.json",
                    score,
                    report,
                ],
                check=True,
            )
            output = read(report)
            saved = read(B / name / "report.json")
            assert output["valid_format"] == trial["valid"]
            assert output["correct_points"] == trial["points"]
            assert output["reward"] == trial["reward"] == int(score.read_text())
            assert score.read_bytes() == (B / name / "reward.txt").read_bytes()
            for obj in (output, saved):
                obj.pop("error", None)
            assert saved == output
            print(
                name,
                output["correct_points"],
                "/",
                output["total_points"],
                "reward",
                output["reward"],
            )


if __name__ == "__main__":
    main()
