"""Offline entrypoint tests and counterfactual reductions, never copied to the image."""
from decimal import Decimal, localcontext
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "solution"))
import invert as inv

ASSETS = ROOT / "environment/assets"
TRUTH = json.loads((ROOT / "tests/gt.json").read_text(), parse_float=Decimal)
EPS = Decimal("0.00060")


def media():
    files = sorted(ASSETS.iterdir())
    assert len(files) == 9
    total = 0
    for file in files:
        blob = file.read_bytes()
        total += len(blob)
        assert blob[:8] == b"\x89PNG\r\n\x1a\n"
        shape = (168, 3580) if file.name == "red.png" else (216, 3840)
        assert struct.unpack(">IIBB", blob[16:26]) == (*shape, 16, 0)
        i = 8
        while i < len(blob):
            size, tag = struct.unpack(">I4s", blob[i:i+8])
            assert tag in (b"IHDR", b"IDAT", b"IEND")
            i += size + 12
        assert i == len(blob) and tag == b"IEND"
    assert total <= 30 * 2**20
    print(f"9 PNGs, IHDR/IDAT/IEND only, {total} bytes")


def run(work):
    (work / "assets").symlink_to(ASSETS, target_is_directory=True)
    log, answer = work / "log", work / "answer.json"
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_PYTHON=sys.executable,
               VLE_LOG_DIR=str(log))

    def grade(expected, payload=None):
        if payload is not None:
            answer.write_bytes(payload if isinstance(payload, bytes) else payload.encode())
        subprocess.run(["bash", ROOT / "tests/test.sh"], env=env, check=True)
        assert (log / "reward.txt").read_text().strip() == str(expected)
        assert json.loads((log / "report.json").read_text()) == {"reward": expected}

    grade(0)
    answer.symlink_to(ROOT / "tests/gt.json")
    grade(0)
    answer.unlink()
    subprocess.run(["bash", ROOT / "solution/solve.sh"], env=env, check=True)
    grade(1)
    oracle = json.loads(answer.read_text())
    errors = [abs(Decimal(str(oracle[k][1])) - z) for k, (_, z) in TRUTH.items()]
    print(f"nop=0 oracle=1; max |dz|={max(errors)} median={np.median(errors)}")

    k = inv.TARGETS[0]
    rest = json.dumps({a: b for a, b in oracle.items() if a != k})

    def submit(token, slot=str(TRUTH[k][0])):
        return '{"' + k + '":[' + slot + ',' + token + '],' + rest[1:]

    invalid = [b"\xff", "", "{", "[]", "null", "{}", rest, submit("0.3") + "x",
               json.dumps(dict(oracle, extra=1)), b" " * 65537,
               "[" * 2000 + "]" * 2000]
    for key in [k, " " + k, k + " "]:
        invalid.append('{"' + key + '":null,' + json.dumps(oracle)[1:])
    for token in ["true", "false", "null", "NaN", "Infinity", "-Infinity", "1e999",
                  "1e999999999999999999999", "[]", "{}", json.dumps(str(oracle[k]))]:
        invalid.append(submit(token))
    for slot in ("true", "null", "0", "25", "[]", str(TRUTH[k][0])+".0",
                 str(TRUTH[k][0])+"e0", json.dumps(str(TRUTH[k][0])), str(TRUTH[inv.TARGETS[1]][0])):
        invalid.append(submit(str(TRUTH[k][1]), slot))
    for malformed in (None, oracle[k][1], [oracle[k][0]], oracle[k]+[0], {}):
        invalid.append(json.dumps({**oracle, k: malformed}))
    for bad in invalid:
        grade(0, bad)
    compact = json.dumps(oracle).encode()
    grade(1, compact.ljust(65536))
    grade(0, compact.ljust(65537))
    grade(1, json.dumps(dict(reversed(list(oracle.items())))))
    with localcontext() as ctx:
        ctx.prec = 100
        for direction in [-1, 1]:
            edge = TRUTH[k][1] + direction * EPS
            grade(1, submit(str(edge)))
            grade(1, submit(str(edge - direction * Decimal("1e-58"))))
            grade(0, submit(str(edge + direction * Decimal("1e-58"))))
    print(f"{len(invalid)} malformed/wrong inputs and 6 precision checks passed")
    return oracle, grade


def alternative_gap(cost, chosen):
    # Every distinct permutation omits at least one edge in the winner.
    best = cost[np.arange(len(chosen)), chosen].sum()
    gaps = []
    for i, j in enumerate(chosen):
        forbidden = -cost.copy()
        forbidden[i, j] = np.inf
        alternative = inv.linear_sum_assignment(forbidden)
        gaps.append(best - cost[alternative].sum())
    return min(gaps)


def controls(oracle, grade):
    labels = inv.TARGETS
    ids = np.arange(len(labels))
    truth = np.array([TRUTH[k][0]-1 for k in labels])
    z = np.array([float(TRUTH[k][1]) for k in labels])
    assert sorted(truth) == list(ids)
    records = json.loads((ROOT/"authoring/record.json").read_text())["samples"]
    assert all(float(records[k]["Z"]) == z[i] for i, k in enumerate(labels))

    def assess(label, slots, values, expected):
        hit = slots == truth
        accurate = abs(values-z) <= float(EPS)
        prediction = {k: [int(s)+1, float(v)] for k, s, v in zip(labels, slots, values, strict=True)}
        grade(expected, json.dumps(prediction))
        print(f"{label}: slots {sum(hit)}, shifts {sum(accurate)}, joint {sum(hit & accurate)}/24")

    b, r = inv.channels(ASSETS)
    slots, shifts, cost = inv.match(b, r)
    assert all(oracle[k] == [int(j)+1, shifts[i, j]] for i, (k, j) in enumerate(zip(labels, slots)))
    gap = alternative_gap(cost, slots)
    assert gap > 0
    local = cost.argmax(1)
    print(f"576 pairs; gap to best other permutation {gap:.8f}; local distinct slots {len(set(local))}")
    assess("local maxima", local, shifts[ids, local], 0)
    assess("text only", ids, np.full(24, .275), 0)
    assess("wrong bijection, correct shifts", np.roll(slots, 1), shifts[ids, slots], 0)
    # Independent-arm line estimates even with the true red association supplied.
    for arm, data in (("blue", np.c_[b, np.zeros_like(r)]), ("red", np.c_[np.zeros_like(b), r])):
        estimates = np.array([inv.Z[inv.score(line, arm).argmax()] for line in data])
        assess(arm+" with privileged pairing", truth, estimates if arm=="blue" else estimates[truth], 0)
        if arm == "blue":
            blue_z = estimates
        else:
            ranked = np.argsort(estimates)[np.argsort(np.argsort(blue_z))]
            assess("pair by independently ranked shifts", ranked, blue_z, 0)
    margins = []
    for i, j in enumerate(slots):
        profile = inv.score(np.r_[b[i], r[j]])
        margins.append(profile.max()-profile[np.abs(inv.Z-z[i]) > float(EPS)].max())
    assert min(margins) > 0
    print(f"Minimum correct-edge gap outside tolerance {min(margins):.8f}")
    for width in (1.1, 1.4):
        j, grid, merit = inv.match(*inv.channels(ASSETS, width))
        print(f"width {width} gap {alternative_gap(merit,j):.8f}")
        assess(f"width {width}", j, grid[ids,j], 1)
    # A red order permutation must move predicted IDs, not the inferred redshifts.
    perm = np.random.default_rng(253).permutation(len(ids))
    j, grid, _ = inv.match(b, r[perm])
    assess("permuted red, before remapping", j, grid[ids,j], 0)
    assess("permuted red, after remapping", perm[j], grid[ids,j], 1)


if __name__ == "__main__":
    media()
    with TemporaryDirectory(dir=sys.argv[1] if len(sys.argv) > 1 else None) as tmp:
        controls(*run(Path(tmp)))
