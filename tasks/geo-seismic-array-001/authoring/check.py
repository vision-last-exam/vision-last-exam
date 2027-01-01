"""Run native entry points, grade malformed inputs, and measure visual controls."""

import copy
from decimal import Decimal, localcontext
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "solution"))
import invert  # noqa: E402

GT = json.loads((ROOT / "tests/gt.json").read_text())


def run(directory):
    work = directory / "workspace"
    log = directory / "logs"
    shutil.copytree(ROOT / "environment/assets", work)
    output = work / "answer.json"
    env = dict(os.environ, VLE_PYTHON=sys.executable, VLE_WORKSPACE_DIR=str(work),
               VLE_LOG_DIR=str(log), PYTHONDONTWRITEBYTECODE="1")

    def grade(expected):
        shutil.rmtree(log, ignore_errors=True)
        subprocess.run([ROOT / "tests/test.sh"], env=env, check=True)
        assert (log / "reward.txt").read_text().strip() == str(expected)
        assert json.loads((log / "report.json").read_text()) == {"reward": expected}

    def submit(obj, expected=0):
        if not isinstance(obj, bytes):
            obj = json.dumps(obj).encode()
        output.write_bytes(obj)
        grade(expected)

    grade(0)
    subprocess.run([ROOT / "solution/solve.sh"], env=env, check=True)
    grade(1)
    oracle = json.loads(output.read_text())
    print("native nop=0 oracle=1")

    good = json.dumps(GT).encode()
    submit(good.ljust(65536), 1)
    bad = [
        b"", b"{", b"null", b"[]", b"\xff", b"{}" * 2, good.ljust(65537),
        b"[" * 2000 + b"]" * 2000, good[:-1] + b',"ties":[]}',
        b'{"\\u0074ies":[],' + good[1:], good[:-1] + b'," ties ":[]}',
        good.replace(b'"locations"', b'"locations "'), dict(GT, extra=[]),
        {k: v for k, v in GT.items() if k != "ties"},
        dict(GT, ties=GT["ties"][::-1]),
        dict(GT, ties=GT["ties"][:1] * 8),
        dict(GT, ties=list(map(float, GT["ties"]))),
        dict(GT, ties=[True] + GT["ties"][1:]),
        dict(GT, locations=[[0, 0, 0]] + GT["locations"][1:]),
        dict(GT, bearings=[360] + GT["bearings"][1:]),
        dict(GT, bearings=[GT["bearings"][0] - 360] + GT["bearings"][1:]),
    ]
    for key in GT:
        for value in (None, {}, GT[key][1:], GT[key] + GT[key][:1]):
            bad.append(dict(GT, **{key: value}))
    for token in ("true", "false", "NaN", "Infinity", "-Infinity", "null", "1e999999",
                  '"number"', json.dumps(str(GT["bearings"][0]))):
        bad.append(good.replace(str(GT["bearings"][0]).encode(), token.encode(), 1))
    for data in bad:
        submit(data)
    # Test both sides of inclusive limits beyond float and default Decimal precision.
    with localcontext() as ctx:
        ctx.prec = 80
        for value, delta in [(x, 12) for x in GT["locations"][0]] + [(GT["bearings"][0], 6)]:
            for sign in (-1, 1):
                for extra in (Decimal(0), Decimal("1e-44")):
                    limit = Decimal(str(value)) + sign * (delta + extra)
                    submit(good.replace(str(value).encode(), str(limit).encode(), 1), int(not extra))
    print(f"invalid={len(bad)}; boundaries=12; exact file-size limit: passed")
    submit({"ties": list(range(1, 9)), "locations": [[0, 0]] * 9, "bearings": [0] * 19})
    print("text-only=0")

    panels = np.stack([invert.read_panel(path) for path in sorted(work.glob("panel??.png"))])
    times = np.stack([invert.lags(panel) for panel in panels])
    _, fit, spectrum = invert.geometry(times)
    answer, costs, _ = invert.invert(times, panels)
    assert answer["ties"] == oracle["ties"] == GT["ties"]
    residual = abs(times - fit)
    live = np.isfinite(times).sum(axis=1)
    print("traces / pairs:", live.sum(), (live * (live - 1)).sum() // 2)
    print("singular values:", spectrum[:3], "tie costs:", costs)
    print("abs delay residual median / p90 / count > 1s:",
          np.nanpercentile(residual, [50, 90]), (residual > 1).sum())
    print("max component / circular error:", location_error(oracle), angular_error(oracle).max())
    xy = full_map(oracle)
    true_xy = full_map(GT)
    separations = abs(true_xy[:, None] - true_xy[None, :]).max(axis=-1)
    print("min station separation (L-inf):", (separations + np.eye(17) * 1000).min())
    scores = np.stack([invert.beam(p, xy) for p in panels])
    best = scores.argmax(axis=1)
    far = abs((np.arange(360) - best[:, None] + 180) % 360 - 180) > 10
    print("min beam gap beyond 10 degrees:",
          (scores.max(axis=1) - np.where(far, scores, -np.inf).max(axis=1)).min())
    print("max beam-only error:", angular_error({"bearings": best}).max())

    held_out = []
    for k in range(len(times)):
        reduced, _, _ = invert.invert(np.delete(times, k, 0), np.delete(panels, k, 0))
        assert reduced["ties"] == GT["ties"]
        held_out.append(location_error(reduced))
    print("leave-one-event-out: all ties correct, worst coordinate:", max(held_out))
    rng = np.random.default_rng(70416)
    jitter = []
    for _ in range(12):
        perturbed = times + rng.integers(-1, 2, size=times.shape) / 20
        noisy, _, _ = invert.invert(perturbed, panels)
        assert noisy["ties"] == GT["ties"]
        jitter.append((location_error(noisy), angular_error(noisy).max()))
    print("12 one-column lag perturbations, worst errors:", np.max(jitter, axis=0))

    # Grant the baselines the complete true map. Only their timing method is tested.
    peaks = np.argmax(abs(panels), axis=2) / 20
    reference = np.array([[signal.correlate(x, p[0]).argmax() - len(x) + 1
                           for x in p] for p in panels]) / 20
    shuffled = np.stack([row[rng.permutation(len(row))] for row in times])
    for name, t, coords in [("absolute peak", peaks, true_xy), ("one reference", reference, true_xy),
                            ("row shuffle", shuffled, true_xy), ("no beam", fit, xy)]:
        if name in {"absolute peak", "one reference"}:
            t[~np.isfinite(times)] = np.nan
        pred = copy.deepcopy(GT)
        pred["bearings"] = [direction(row, coords) for row in t]
        submit(pred)
        print(name, "bearings within tolerance:", (angular_error(pred) <= 6).sum(), "reward=0")
    order = rng.permutation(len(times))
    shuffled_answer, _, _ = invert.invert(times[order], panels[order])
    submit(shuffled_answer)
    print("event order shuffled, reward=0")


def location_error(answer):
    return abs(np.array(answer["locations"]) - GT["locations"]).max()


def angular_error(answer):
    return abs((np.array(answer["bearings"]) - GT["bearings"] + 180) % 360 - 180)


def full_map(answer):
    xy = np.empty((17, 2))
    ties = np.array(answer["ties"]) - 1
    xy[ties] = invert.SITES
    xy[np.delete(np.arange(17), ties)] = answer["locations"]
    return xy


def direction(row, xy):
    mask = np.isfinite(row)
    x, y, _ = np.linalg.lstsq(np.c_[xy[mask], np.ones(mask.sum())], row[mask], rcond=None)[0]
    return float(np.degrees(np.arctan2(-x, -y)) % 360)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=sys.argv[1] if len(sys.argv) > 1 else None) as tmp:
        run(Path(tmp))
