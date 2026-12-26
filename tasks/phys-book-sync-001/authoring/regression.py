"""Exercise the submitted shell entry points without a container."""

from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def main(folder):
    work = folder / "workspace"
    log = folder / "log"
    shutil.copytree(ROOT / "environment" / "assets", work)
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(log))
    output = work / "answer.json"
    gt = json.loads((ROOT / "tests" / "gt.json").read_text())

    def run(entry):
        subprocess.run(["bash", str(ROOT / entry)], env=env, cwd=work, check=True)

    def check(expected):
        run("tests/test.sh")
        if (log / "reward.txt").read_text().strip() != str(expected):
            raise ValueError("Unexpected reward")
        if json.loads((log / "report.json").read_text())["reward"] != expected:
            raise ValueError("Inconsistent report")

    check(0)
    run("solution/solve.sh")
    check(1)
    for i, j in product(range(1, 4), repeat=2):
        prediction = {"match": f"A{i}+B{j}"}
        output.write_text(json.dumps(prediction))
        check(int(prediction == gt))

    valid = json.dumps(gt).encode()
    output.write_bytes(valid.ljust(4096))
    check(1)
    for data in (
        b"", b"not json", b"[]", b"null", b"{}", b'{"match": 3}',
        b'{"match": "a1+b2"}', b'{"match": "A1+B4"}', b'{"match": ["A1+B2"]}',
        b'{"match": "A1+B2",' + valid[1:], valid[:-1] + b',"match":"A1+B2"}',
        valid[:-1] + b',"extra":1}', valid + valid, valid.ljust(4097), b"\xff" + valid,
    ):
        output.write_bytes(data)
        check(0)

    # Permuting the clip names must move the prediction with the content.
    for side in "AB":
        first, second = (work / f"{side}{i}.mp4" for i in (1, 3))
        tmp = work / "swap"
        first.rename(tmp)
        second.rename(first)
        tmp.rename(second)
    output.unlink()
    run("solution/solve.sh")
    expected = gt["match"].translate(str.maketrans("13", "31"))
    if json.loads(output.read_text()) != {"match": expected}:
        raise ValueError("Oracle did not follow the renamed clips")
    print("PASS: nop, oracle, all nine choices, format checks and clip permutation")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        main(Path(tmp))
