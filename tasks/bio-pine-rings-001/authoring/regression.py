"""Local wrapper and boundary checks for bio-pine-rings-001."""

from itertools import permutations
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import evaluate


def run(base):
    import shutil
    work = base / "workspace"
    logs = base / "logs"
    shutil.copytree(ROOT / "environment/assets", work)
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(logs))
    path = work / "answer.json"

    def check_entry(expected):
        subprocess.run(["bash", ROOT / "tests/test.sh"], check=True, env=env, cwd=work)
        assert (logs / "reward.txt").read_text().strip() == str(expected)
        assert json.loads((logs / "report.json").read_text())["reward"] == expected

    check_entry(0)
    subprocess.run(["bash", ROOT / "solution/solve.sh"], check=True, env=env, cwd=work)
    check_entry(1)
    valid = path.read_bytes()
    answer = json.loads(valid)
    gt = json.loads((ROOT / "tests/gt.json").read_text())

    def check(raw, reward):
        path.write_bytes(raw)
        assert evaluate(path)["reward"] == reward, raw

    for perm in permutations("ABCD"):
        item = dict(answer, order="".join(perm))
        check(json.dumps(item).encode(), int(item["order"] == gt["order"]))
    for k, (lo, hi) in gt["ranges"].items():
        for r in [lo - 1, lo, hi, hi + 1, False, None, float(lo), str(lo), -1, [], {}]:
            item = dict(answer, radii={**answer["radii"], k: r})
            check(json.dumps(item).encode(), int(type(r) is int and lo <= r <= hi))
    check(valid.ljust(4096), 1)
    for bad in [
        b"", b"[]", b"{}", b"false", b"null", b"\xff", b"{", valid + valid,
        valid.ljust(4097), b'{"order":"ABCD",' + valid[1:],
        valid.replace(b'"radii": {', b'"radii": {"A":0,'),
        json.dumps(dict(answer, extra=1)).encode(),
        json.dumps(dict(answer, order="AAAA")).encode(),
        json.dumps(dict(answer, radii={**answer["radii"], "E": 0})).encode(),
        json.dumps(dict(answer, radii={"A": 0})).encode(),
    ]:
        assert bad != valid
        check(bad, 0)

    # Content, not the probe names, should control the ordering and the radii.
    point_file = work / "probes.json"
    probes = json.loads(point_file.read_text())
    flip = str.maketrans("ABCD", "BCDA")
    probes["points"] = {k.translate(flip): v for k, v in probes["points"].items()}
    point_file.write_text(json.dumps(probes))
    path.unlink()
    subprocess.run(["bash", ROOT / "solution/solve.sh"], check=True, env=env, cwd=work)
    assert json.loads(path.read_text()) == {
        "order": answer["order"].translate(flip),
        "radii": {k.translate(flip): v for k, v in answer["radii"].items()},
    }
    print("PASS: oracle, nop, permutations, endpoints, invalid answers, probe relabeling")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
