"""Run valid, near-miss and hostile inputs through the public verifier entrypoint."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import sys
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
GT = json.loads((ROOT / "tests/gt.json").read_text())


def main(folder):
    answer = folder / "answer.json"

    def check(reward=0, correct=None, ordered=None):
        proc = subprocess.run(
            ["bash", str(ROOT / "tests/test.sh")],
            env=dict(
                os.environ,
                VLE_PYTHON=sys.executable,
                VLE_WORKSPACE_DIR=str(folder),
                VLE_LOG_DIR=str(folder),
            ),
            timeout=5,
            capture_output=True,
            check=True,
        )
        assert not proc.stderr
        assert (folder / "reward.txt").read_bytes() == f"{reward}\n".encode()
        report = json.loads((folder / "report.json").read_text())
        assert report["reward"] == reward
        if ordered is not None:
            assert report["correct_order"] == ordered
        if correct is not None:
            assert report["correct_cards"] == correct
        (folder / "reward.txt").unlink()
        (folder / "report.json").unlink()

    check()
    for special in [
        lambda: answer.mkdir(),
        lambda: answer.symlink_to(ROOT / "tests/gt.json"),
        lambda: os.mkfifo(answer),
    ]:
        special()
        check()
        if answer.is_symlink() or not answer.is_dir():
            answer.unlink()
        else:
            answer.rmdir()
    for payload in (
        b"",
        b"{",
        b"[]",
        b"0",
        b"null",
        b"\xff",
        b"1" * 7000,
        b"[" * 5000 + b"]" * 5000,
        b'{"A":[],"A":[]}',
        b'{"A":"\\ud800"}',
        b"NaN",
        b"-Infinity",
        b"Infinity",
        b"1e999",
        b" " * 65537,
    ):
        answer.write_bytes(payload)
        check()
    s = json.dumps(GT)
    answer.write_text(s.ljust(65536))
    check(1, 32, 152)
    for text in [
        s.ljust(65537),
        s + s,
        s.replace('"cards":', '"order":[],"cards":', 1),
        s.replace('"order":', '"order":null,"order":', 1),
        s.replace("{", '{"A":[],', 1),
        s.replace("}", ',"I":[]}', 1),
    ]:
        answer.write_text(text)
        check()
    for name in GT:
        obj = deepcopy(GT)
        del obj[name]
        answer.write_text(json.dumps(obj))
        check()
        for row in (
            None,
            True,
            {},
            [],
            GT[name]["cards"][:-1],
            GT[name]["cards"] + ["AS"],
            [GT[name]["cards"][0]] * 4,
        ):
            answer.write_text(json.dumps({**GT, name: {**GT[name], "cards": row}}))
            check()
        a = GT[name]["order"]
        for field in (
            None,
            [],
            {},
            True,
            0,
            {"cards": []},
            {"order": []},
            {**GT[name], "extra": 0},
        ):
            answer.write_text(json.dumps({**GT, name: field}))
            check()
        for order in (
            False,
            {},
            None,
            a[:-1],
            a + [1],
            *[
                [v] + a[1:]
                for v in (
                    0,
                    False,
                    True,
                    1.0,
                    float(a[0]),
                    float("nan"),
                    float("inf"),
                    [],
                    {},
                    None,
                    str(a[0]),
                    -a[1],
                    len(a) + 1,
                    10**40,
                )
            ],
        ):
            answer.write_text(json.dumps({**GT, name: {**GT[name], "order": order}}))
            check()
        for i in range(len(a)):
            wrong = deepcopy(GT)
            row = wrong[name]["order"]
            row[i] *= -1
            answer.write_text(json.dumps(wrong))
            check(0, 32, 151)
            row[i] *= -1
            row[i], row[i - 1] = row[i - 1], row[i]
            answer.write_text(json.dumps(wrong))
            check(0, 32, 150)
        for idx in range(4):
            wrong = deepcopy(GT)
            wrong[name]["cards"][idx] = "AS"
            answer.write_text(json.dumps(wrong))
            check(0, 31)
            wrong = deepcopy(GT)
            row = wrong[name]["cards"]
            row[idx], row[idx - 1] = row[idx - 1], row[idx]
            answer.write_text(json.dumps(wrong))
            check(0, 30)
    for item in (
        True,
        1,
        1.5,
        None,
        [],
        {},
        "ks",
        "1S",
        "KS ",
        "\u2665",
        "X",
        "A",
        "10",
        "AS/AC",
        float("nan"),
        float("inf"),
        -float("inf"),
    ):
        bad = deepcopy(GT)
        bad["B"]["cards"][1] = item
        answer.write_text(json.dumps(bad))
        check()
    print(
        "PASS missing, directory, symlink, FIFO, invalid JSON, schema, all 32 single errors, 32 card swaps, 152 sign flips, 152 order swaps, size boundary and exact answer"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
