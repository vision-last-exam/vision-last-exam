"""Offline verifier controls and replay of final client output only."""
import copy
from hashlib import sha256
import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"


def score(raw):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        log = work / "logs"
        if raw is not None:
            (work / "answer.json").write_text(raw)
        subprocess.run(
            ["bash", TESTS / "test.sh"],
            env=dict(os.environ, VLE_WORKSPACE_DIR=tmp, VLE_LOG_DIR=str(log)),
            cwd=work,
            check=True,
        )
        result = json.loads((log / "report.json").read_text())
        assert (log / "reward.txt").read_text().strip() == str(result["reward"])
        return result


def control():
    truth = json.loads((TESTS / "gt.json").read_text())
    spec = importlib.util.spec_from_file_location("verifier", TESTS / "evaluate.py")
    grader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grader)
    correct = json.dumps(truth)
    assert score(correct)["reward"] == 1
    for raw in [
        None,
        "",
        "{",
        "null",
        "[]",
        "{}",
        correct + " " * 4096,
        '{"tracks":{},' + correct[1:],
        correct.replace('"A":', '"A":"Cu","A":'),
        correct[:-1] + ',"unexpected":1}',
    ]:
        assert not score(raw)["reward"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "answer.json"

        def test(obj, expect, valid):
            path.write_text(json.dumps(obj))
            r = grader.evaluate(path)
            assert r["reward"] == expect and r["valid_format"] == valid

        for key, section in truth.items():
            for field in section:
                bad = copy.deepcopy(truth)
                del bad[key][field]
                test(bad, 0, False)
        for symbols in itertools.permutations(["Fe", "Cu", "Pb"]):
            for b, c in itertools.product(
                ["N0", "N1", "N2", "N3", "H0", "H1", "H2", "H3"], repeat=2
            ):
                changed = dict(
                    truth, elements=dict(zip("ABC", symbols)), align=dict(B=b, C=c)
                )
                test(changed, int(changed == truth), True)
        for key, track in truth["tracks"].items():
            bad = copy.deepcopy(truth)
            bad["tracks"][key] = track[2:] + track[:2]
            test(bad, 0, True)
            for replacement in (
                False,
                True,
                float(track[0]),
                str(track[0]),
                -1,
                17,
                None,
            ):
                bad["tracks"][key] = [replacement] + track[1:]
                test(bad, 0, False)
            for segment in (
                [0, 0, 0, 0],
                [1, 1, 4, 3],
                [0, 0, 2, 2],
                {},
                None,
                track[:-1],
            ):
                bad["tracks"][key] = segment
                test(bad, 0, False)
    naive = dict(
        elements=dict(A="Fe", B="Cu", C="Pb"),
        align=dict(B="N0", C="N0"),
        tracks={f"T{i+1}": [0, i, 3, i] for i in range(4)},
    )
    print("Text-only ordered guess", score(json.dumps(naive)))
    print("Passed controls including 384 registrations with all other fields fixed.")


def main():
    control()
    trials = json.loads(Path(__file__).with_name("trials.json").read_text())
    for f in (ROOT / "instruction.md", ROOT / "environment/assets/plate.png"):
        assert sha256(f.read_bytes()).hexdigest() == trials["sha256"][f.name]
    for trial in trials["trials"]:
        report = score(trial["response"])
        assert report == trial["report"]
        print(trial["model"], report)


if __name__ == "__main__":
    main()
