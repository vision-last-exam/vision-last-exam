from pathlib import Path
import sys, itertools as it, json, tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tests"))
from evaluate import evaluate

gt = json.loads((root / "tests/gt.json").read_text())
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "answer.json"
    assert evaluate(p)["reward"] == 0

    def check(o):
        p.write_text(json.dumps(o))
        return evaluate(p)["reward"]

    assert check(gt) == check(dict(gt, missing=gt["missing"][::-1])) == 1
    for u in (
        b"{",
        b"[]",
        b"\xff",
        b"null",
        b" " * 8193,
        b'{"pair":null,' + json.dumps(gt).encode()[1:],
    ):
        p.write_bytes(u)
        assert evaluate(p)["reward"] == 0
    for u in [
        dict(gt, extra=0),
        dict(gt, missing=gt["missing"] * 2),
        dict(gt, pair=gt["pair"][::-1]),
        dict(gt, counts=[True] * 44),
        dict(gt, pair=list(map(float, gt["pair"]))),
        dict(gt, missing=[None]),
    ]:
        assert check(u) == 0
    assert (
        sum(check(dict(gt, pair=pair)) for pair in it.combinations(range(1, 105), 2))
        == 1
    )
    for i in range(44):
        c = gt["counts"][:]
        c[i] = 1 + c[i] % 44
        assert check(dict(gt, counts=c)) == 0
    for i in range(len(gt["missing"])):
        assert check(dict(gt, missing=gt["missing"][:i] + gt["missing"][i + 1 :])) == 0
    print(
        "PASS. 5,356 pulse pairs, 44 count changes, 9 omissions, malformed and duplicate input tests."
    )
