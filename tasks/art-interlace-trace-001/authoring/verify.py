"""Offline checks for the verifier and the saved visual trials."""
import hashlib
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
        if raw is not None:
            (work / "answer.json").write_text(raw)
        log = work / "logs"
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(log))
        subprocess.run(["bash", TESTS / "test.sh"], cwd=work, check=True, env=env)
        result = json.loads((log / "report.json").read_text())
        assert result["reward"] == int((log / "reward.txt").read_text())
        return result


def main():
    raw = (TESTS / "gt.json").read_text()
    code = json.loads(raw)["partners"]
    assert score(raw)["reward"] == 1
    for bad in [
        None,
        "",
        "{",
        "null",
        "[]",
        "{}",
        raw + " " * 4096,
        raw.rstrip()[:-1] + ',"partners":[]}',
    ]:
        assert score(bad)["reward"] == 0
    # Duplicate with a correct last value must not pass via last-key wins.
    assert score('{"partners":[],' + raw[1:])["reward"] == 0
    assert score(raw.rstrip()[:-1] + ',"extra":true}')["reward"] == 0
    for value in [False, True, float(code[0]), str(code[0]), code[-1], 0, -2, 73]:
        assert not score(json.dumps({"partners": [value] + code[1:]}))["valid_format"]
    for lst in [code[:-1], code + [12], None, str(code), ""]:
        assert not score(json.dumps({"partners": lst}))["valid_format"]
    spec = importlib.util.spec_from_file_location("grader", TESTS / "evaluate.py")
    grader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grader)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "answer.json"
        for i, j in itertools.combinations(range(36), 2):
            perm = code.copy()
            perm[i], perm[j] = perm[j], perm[i]
            path.write_text(json.dumps({"partners": perm}))
            assert grader.evaluate(path) == {
                "reward": 0,
                "valid_format": True,
                "correct_pairs": 34,
            }
    print("Verifier controls and 630 swaps passed")
    naive = json.dumps({"partners": list(range(2, 73, 2))})
    print("No image, pair consecutive visits", score(naive))
    records = json.loads(Path(__file__).with_name("trials.json").read_text())
    for path in [ROOT / "instruction.md", ROOT / "environment/assets/detail.png"]:
        assert (
            hashlib.sha256(path.read_bytes()).hexdigest()
            == records["sha256"][path.name]
        )
    for record in records["trials"]:
        result = score(record["response"])
        assert result == record["report"]
        # Check whether an otherwise accurate trace merely started elsewhere.
        walk = json.loads(Path(__file__).with_name("tracing.json").read_text())["walk"]
        answer = json.loads(record["response"])["partners"]

        def matches(w):
            return sum(k == 2 + 2 * w[1::2].index(c) for k, c in zip(answer, w[::2]))

        best = max(
            matches(w[i:] + w[:i]) for w in (walk, walk[::-1]) for i in range(len(w))
        )
        print(record["model"], result, "best reindexing", best)


if __name__ == "__main__":
    main()
