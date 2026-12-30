"""Verify the released package inputs and reproduce its scores using the original verifier.
Run python3 -B authoring/astra-high/verify.py within an unpacked copy of the task and
use its ordinary environment dependencies. No solver-supplied program is executed.
"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def check(data, expected):
    if (
        not data.is_file()
        or data.is_symlink()
        or hashlib.sha256(data.read_bytes()).hexdigest() != expected
    ):
        raise ValueError(data.name)


def main():
    directory = Path(__file__).resolve().parent
    root = directory.parents[1]
    trial = json.loads((directory / "trial.json").read_text())
    for filename, digest in trial["frozen"]["fingerprints"].items():
        if filename == "task.toml":
            original = directory / "tested-metadata.txt"
            check(original, digest)
            before = original.read_bytes()
            old_name = b"vle/comm-stop-restoration-001"
            new_name = b"vle/comm-gallery-ledgers-001"
            if before.count(old_name) != 1:
                raise ValueError("trial metadata")
            changed = before.replace(old_name, new_name)
            check(root / filename, hashlib.sha256(changed).hexdigest())
            continue
        check(root / filename, digest)
    for key, digest in trial["frozen"]["inputs"].items():
        path = (
            root / "instruction.md"
            if key == "instruction.md"
            else root / "environment/assets" / Path(key).relative_to("workspace")
        )
        check(path, digest)
    for name, digest in trial.get("replay_files", {}).items():
        check(directory / "program" / name, digest)
    for name in ["answer.json", "report.json", "replay-report.json"]:
        if name + "_sha256" in trial:
            check(directory / name, trial[name + "_sha256"])
    with tempfile.TemporaryDirectory() as scratch:
        ws = Path(scratch) / "ws"
        log = Path(scratch) / "logs"
        shutil.copytree(root / "environment/assets", ws)
        if "answer.json_sha256" in trial:
            shutil.copyfile(directory / "answer.json", ws / "answer.json")
        env = dict(
            os.environ,
            VLE_WORKSPACE_DIR=str(ws),
            VLE_LOG_DIR=str(log),
            VLE_PYTHON=sys.executable,
            VLE_PRED_FILE=str(ws / "answer.json"),
            PYTHONDONTWRITEBYTECODE="1",
        )
        subprocess.run(
            ["bash", str(root / "tests/test.sh")],
            cwd=ws,
            env=env,
            check=True,
            timeout=620,
        )
        reward = float((log / "reward.txt").read_text().strip())
        if reward != trial["reward"]:
            raise ValueError("score mismatch")
        print("PASS", trial["frozen"]["task"], "reward", reward)


if __name__ == "__main__":
    main()
