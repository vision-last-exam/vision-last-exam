"""Run the two Harbor shell entry points on oracle, adversarial and baseline answers."""

import argparse
import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy
import scipy

ROOT = Path(__file__).resolve().parents[1]


def trial(work, predictions):
    answer = work / "answer.json"
    logs = work / "logs"
    env = dict(
        os.environ,
        VLE_WORKSPACE_DIR=str(work),
        VLE_PYTHON=sys.executable,
        VLE_LOG_DIR=str(logs),
    )

    invocations = 0

    def run(expected):
        nonlocal invocations
        invocations += 1
        subprocess.run(
            ["bash", str(ROOT / "tests/test.sh")],
            check=True,
            env=env,
            stdout=subprocess.DEVNULL,
        )
        report = json.loads((logs / "report.json").read_text())
        assert (logs / "reward.txt").read_text() == f"{expected}\n" and report[
            "reward"
        ] == expected, report
        return report

    def submit(obj, expected=0):
        answer.write_text(json.dumps(obj))
        return run(expected)

    nop = run(0)
    answer.symlink_to(ROOT / "tests/gt.json")
    run(0)
    answer.unlink()
    subprocess.run(["bash", str(ROOT / "solution/solve.sh")], check=True, env=env)
    truth = json.loads((ROOT / "tests/gt.json").read_text())
    oracle = json.loads(answer.read_text())
    for key, row in truth.items():
        if key.startswith("L") and row is not None:
            x, y, w, h = row
            assert oracle[key] == [x + w // 2, y + h // 2]
        else:
            assert oracle[key] == row
    ideal = run(1)
    assert ideal["correct_segments"] == 80 and ideal["correct_lesion_cases"] == 24
    positives = [k for k, r in truth.items() if k.startswith("L") and r is not None]
    controls = [k for k, r in truth.items() if k.startswith("L") and r is None]
    assert ideal["correct_controls"] == len(controls) and ideal[
        "localized_lesions"
    ] == len(positives)
    assert all(d == 0 for d in ideal["distance_to_box_px"].values())
    p, q = positives[:2]
    c, d = controls[:2]
    raw_oracle = answer.read_bytes()
    answer.write_bytes(raw_oracle.ljust(65536, b" "))
    run(1)
    for raw in [
        b"{",
        b"null",
        b"\xff",
        raw_oracle.ljust(65537, b" "),
        b'{"A01":null,' + raw_oracle[1:],
        b'{"L24":null,' + raw_oracle[1:],
    ]:
        answer.write_bytes(raw)
        assert "error" in run(0)
    submit({k: v for k, v in oracle.items() if k != "A01"})
    submit({k: v for k, v in oracle.items() if k != c})
    submit({**oracle, "extra": []})
    for bad in [
        None,
        True,
        False,
        "123",
        -1,
        512,
        0.0,
        1.0,
        float("nan"),
        float("inf"),
        [],
        {},
    ]:
        assert "error" in submit({**oracle, p: [bad, 123]})
        assert "error" in submit({**oracle, c: [123, bad]})
    for bad in [False, True, 1, "null", {}, [1]]:
        assert "error" in submit({**oracle, c: bad})
    for bad in ["2a", 16, None, True, "", []]:
        assert "error" in submit({**oracle, "A01": [bad, *oracle["A01"][1:]]})
    for key in ["A01", p]:
        submit({**oracle, key: oracle[key][1:]})
        submit({**oracle, key: oracle[key] * 2})
    # A single wrong triage decision is a valid answer and may pass.
    assert submit({**oracle, p: None}, 1)["correct_lesion_cases"] == 23
    assert submit({**oracle, c: [511, 0]}, 1)["correct_lesion_cases"] == 23
    for changes in [
        {p: None, q: None},
        {c: [511, 0], d: [0, 511]},
        {p: None, c: oracle[p]},
    ]:
        assert submit({**oracle, **changes})["correct_lesion_cases"] == 22
    boundary = deepcopy(oracle)
    for i in range(2):
        boundary["A01"][i] = "1" if oracle["A01"][i] != "1" else "2"
    boundary[p] = None
    result = submit(boundary, 1)
    assert result["correct_segments"] == 78 and result["correct_lesion_cases"] == 23
    wrong = deepcopy(boundary)
    wrong["A01"][2] = "1" if oracle["A01"][2] != "1" else "2"
    assert submit(wrong)["correct_segments"] == 77
    x, y, w, h = truth[q]
    for xy, expected in [
        ([x, y], 1),
        ([x + w, y + h], 1),
        ([x - 3, y], 1),
        ([x + w, y + h + 3], 1),
        ([x - 2, y - 2], 1),
        ([x - 3, y - 1], 0),
        ([x + w + 3, y + h + 1], 0),
        ([x, y - 4], 0),
    ]:
        assert (
            submit({**boundary, q: xy}, expected)["correct_lesion_cases"]
            == 22 + expected
        )

    def stats(report):
        return {
            k: report[k]
            for k in (
                "correct_segments",
                "correct_lesion_cases",
                "localized_lesions",
                "correct_controls",
                "reward",
            )
        }

    out = {
        "python": sys.version.split()[0],
        "opencv": cv2.__version__,
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "nop_reward": nop["reward"],
        "oracle": stats(ideal),
        "threshold": stats(result),
        "baselines": {},
    }
    for name in ("blackhat", "width", "frangi", "temporal"):
        cand = json.loads((predictions / (name + ".json")).read_text())
        report = submit(cand)
        cases_only = submit(
            {**cand, **{k: v for k, v in oracle.items() if k.startswith("A")}}
        )
        codes_only = submit(
            {**cand, **{k: v for k, v in oracle.items() if k.startswith("L")}}
        )
        out["baselines"][name] = {
            **stats(report),
            "reward_with_perfect_codes": cases_only["reward"],
            "reward_with_perfect_cases": codes_only["reward"],
            "predicted_nulls": sum(v is None for v in cand.values()),
            "hits": [
                k
                for k, distance in report["distance_to_box_px"].items()
                if distance <= 3
            ],
            "predictions": cand,
        }
    out["verifier_invocations"] = invocations
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        print(json.dumps(trial(Path(tmp), args.predictions), indent=2))
