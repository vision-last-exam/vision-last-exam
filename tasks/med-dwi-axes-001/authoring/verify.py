"""Run entry points on temporary copies; include non-oracle and edge cases."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(folder):
    work, logs = folder / "work", folder / "logs"
    shutil.copytree(ROOT / "environment" / "assets", work)
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(logs),
               VLE_PYTHON=sys.executable)
    answer = work / "answer.json"
    gt = json.loads((ROOT / "tests" / "gt.json").read_text())

    def check(label, expected, raw=None):
        if raw is not None:
            answer.write_bytes(raw if isinstance(raw, bytes) else raw.encode())
        if logs.exists():
            shutil.rmtree(logs)
        subprocess.run(["bash", ROOT / "tests" / "test.sh"], check=True, env=env)
        assert (logs / "reward.txt").read_text().strip() == str(expected), label
        assert json.loads((logs / "report.json").read_text()) == {"reward": expected}
        print(label, expected)

    check("nop", 0)
    subprocess.run(["bash", ROOT / "solution" / "solve.sh"], check=True, env=env)
    check("oracle", 1)
    check("exact", 1, json.dumps(gt))
    check("antipodal", 1, json.dumps({k: [-x for x in v] for k, v in gt.items()}))
    # q42 has direction a, with b perpendicular and of exactly equal norm.
    a, b = [36, 54, 68], [-86, 12, 36]
    assert gt["q42"] == [x * 1000 for x in a]
    for i, expected in [(999, 1), (1000, 1), (1001, 0)]:
        v = [10000*x + i*y for x, y in zip(a, b)]
        check(f"tan={i}/10000", expected, json.dumps(gt | {"q42": v}))
    for limit, expected in [(1000000, 1), (1000001, 0)]:
        check(f"range={limit}", expected, json.dumps(gt | {"q42": [529412, 794118, limit]}))
    valid = json.dumps(gt)
    head = json.dumps(gt["q01"])
    invalid = {
        "empty": "", "broken": "{", "bad utf8": b"\xff", "wrong object": "[]",
        "missing": json.dumps({k: v for k, v in gt.items() if k != "q01"}),
        "extra": json.dumps(gt | {"c1": [1, 2, 3]}),
        "duplicate": '{"q01":' + head + "," + valid[1:],
        "escaped duplicate": '{"q0\\u0031":' + head + "," + valid[1:],
        "padded collision": json.dumps(gt | {" q01": gt["q01"]}),
        "padded only": valid.replace('"q01"', '"q01 "'),
        "swapped": json.dumps(gt | {"q01": gt["q02"], "q02": gt["q01"]}),
        "repeated axis": json.dumps(gt | {"q01": gt["q02"]}),
        "zero": valid.replace(head, "[0,0,0]"),
        "short": valid.replace(head, "[1,2]"),
        "long": valid.replace(head, head[:-1] + ",0]"),
        "null": valid.replace(head, "null"),
        "nesting": "[" * 2000 + "]" * 2000,
    }
    for name, token in [("boolean", "true"), ("string", '"33534"'), ("decimal", "33534.0"),
                        ("exponent", "33534e0"), ("NaN", "NaN"), ("Infinity", "Infinity"),
                        ("negative infinity", "-Infinity"), ("huge integer", "9"*5000)]:
        invalid[name] = valid.replace("33534", token, 1)
    for name, text in invalid.items():
        check(name, 0, text)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=sys.argv[1] if len(sys.argv) > 1 else None) as tmp:
        run(Path(tmp))
