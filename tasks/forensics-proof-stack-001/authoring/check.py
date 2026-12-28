"""Native offline regression, visual ablations and all-history margin bounds."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "solution"))
from solve import Histories, affinities, answer, read  # noqa: E402


def exercises(folder, truth):
    work = folder / "workspace"
    shutil.copytree(ROOT / "environment/assets", work)
    logs = folder / "logs"
    env = dict(os.environ, VLE_PYTHON=sys.executable, VLE_WORKSPACE_DIR=str(work),
               VLE_LOG_DIR=str(logs))
    output = work / "answer.json"

    def grade(expected):
        if logs.exists():
            shutil.rmtree(logs)
        subprocess.run([ROOT / "tests/test.sh"], env=env, check=True, cwd=work)
        assert (logs / "reward.txt").read_text().strip() == str(expected)
        assert json.loads((logs / "report.json").read_text()) == {"reward": expected}

    grade(0)
    subprocess.run([ROOT / "solution/solve.sh"], env=env, check=True, cwd=work)
    grade(1)
    result = json.loads(output.read_text())
    assert result == truth
    output.write_text(json.dumps(dict(reversed(list(truth.items()))), indent=4))
    grade(1)
    encoded = json.dumps(truth)
    dup = '"P01":' + json.dumps(truth["P01"]) + ","
    invalid = [b"\xff", b"", "{", "null", "false", "[]", "{}", "1", encoded * 2,
               "{" + dup + encoded[1:], "{" + dup.replace("P01", "P\\u00301") + encoded[1:],
               encoded.replace('"P01"', '" P01"'), encoded.replace('"P01"', '"p01"'),
               json.dumps({**truth, "P01 ": truth["P01"]}),
               json.dumps({**truth, "extra": []}), json.dumps(dict(list(truth.items())[1:])),
               "[" * 1300 + "]" * 1300]
    for value in [None, {}, 1, False, "1", [], truth["P01"][:2], truth["P01"] + [1]]:
        invalid.append(json.dumps({**truth, "P01": value}))
    for target in (1, 20):
        key = next(key for key, row in truth.items() if target in row)
        for token in ["0", "21", "-1", "true", "false", "null", "NaN", "Infinity", "-Infinity",
                      f'"{target}"', f"{target}.0", f"{target}e0", "2" if target == 1 else "19"]:
            modified = [v if v != target else "TOKEN" for v in truth[key]]
            invalid.append(json.dumps({**truth, key: modified}).replace('"TOKEN"', token))
    for bad in invalid:
        output.write_bytes(bad if isinstance(bad, bytes) else bad.encode())
        grade(0)
    print("nop=0, oracle=1, reordered=1, rejected malformed/wrong:", len(invalid))

    def fail(candidate):
        output.write_text(json.dumps(answer(candidate)))
        grade(0)

    # Combinatorially legal text-only answer: six distinct undirected gaps.
    blind = (np.arange(20)[:, None] + [0, 1, 4, 6]) % 20
    fail(blind)
    print("text-only cyclic design=0")
    return read(work), fail


def controls(images, truth, fail):
    h = Histories(len(images))
    n = h.n
    ledger = np.array([[i, *[v-1 for v in truth[f"P{i+1:02d}"]]] for i in range(n)])
    actual = (h.rows == ledger[h.rows[:, 0]]).all(axis=1)
    assert np.all(h.slots @ actual == 1) and np.max(h.pairs @ actual) == 1
    choices = h.rows.reshape(n, -1, 4)
    rng = np.random.default_rng(21468)

    def weak(name, rows):
        print(name, "placements", np.sum(rows[:, 1:] == ledger[:, 1:]),
              "/60, histories", np.sum((rows == ledger).all(axis=1)), "/20")
        fail(rows)

    def best(values):
        return choices[np.arange(n), values.reshape(n, -1).argmax(axis=1)]

    def pairwise(scores):
        return np.column_stack([np.arange(n)] + [linear_sum_assignment(-s)[1] for s in scores])

    scores = affinities(images)
    weights = h.weights(scores)
    weak("three independent bijections", pairwise(scores))
    weak("six links, local", best(weights))
    weak("without pair exclusion, modal LP", best(h.maximize(weights, exclusive=False)[0]))
    weak("unwhitened, modal LP", best(h.maximize(h.weights(affinities(images, False)))[0]))
    weak("mirrored illumination", h.decode(images[:, :, ::-1]))
    weak("shuffled proof labels", h.decode(images[rng.permutation(n)]))
    erased = np.rint(images.mean(0) + rng.normal(0, 1.35, images.shape)).clip(0, 255)
    weak("mean type with fresh noise", pairwise(affinities(erased)))

    noisy = (images + rng.integers(-1, 2, images.shape)).clip(0, 255)
    for name, sample in [("full", images), ("top", images[:, :260]),
                         ("bottom", images[:, 260:]), ("zero+point", images[:, :, :50]),
                         ("nine", images[:, :, 50:]), ("one code noise", noisy)]:
        w = h.weights(affinities(sample))
        value = w[actual].sum()
        _, upper = h.maximize(w, exclude=actual)
        print(f"{name}: true {value:.6f}, other <= {upper:.6f}, gap >= {value-upper:.6f}")
        assert value - upper > 0.05


if __name__ == "__main__":
    reference = json.loads((ROOT / "tests/gt.json").read_text())
    with TemporaryDirectory() as tmp:
        pixels, reject = exercises(Path(tmp), reference)
        controls(pixels, reference, reject)
