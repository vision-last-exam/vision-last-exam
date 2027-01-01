"""Component gates, exact threshold and label-assisted controls for the drift exercise."""
from pathlib import Path
import json
import sys
import numpy as np
from audit import ROOT, extract

sys.path.insert(0, str(ROOT / "tests"))
import evaluate


def pack(rows):
    obj = {"curve": np.round(np.asarray(rows, dtype=float), 6).tolist()}
    return evaluate.parse(json.dumps(obj).encode())


def boundary():
    synthetic = np.resize([1, 1, 0.25, 0.25, -1, -1, -0.25, -0.25], (92, 2))
    ref = pack(synthetic)
    for offset in (-1, 0, 1):
        r = evaluate.evaluate(pack(synthetic * (0.5 + offset / 1e6)), ref)
        assert r["reward"] == (offset >= 0)
        assert (r["quality"] == 0.80) == (offset == 0)
    raw = json.dumps({"curve": synthetic.tolist()}).encode()
    for token in (b"true", b"false", b"null", b"[]", b'"0"', b"1.000000000000001", b"1e-8",
                  b"1e-900", b"NaN", b"Infinity", b"-1.1", b"{}"):
        invalid = raw.replace(b"1.0", token, 1)
        try:
            evaluate.parse(invalid)
        except (ValueError, ArithmeticError):
            continue
        raise AssertionError(token)
    for bad in (b"", b"{}", raw + b" " * 131073, b'{"curve":null,' + raw[1:],
                b'{"extra":1,' + raw[1:], b'{"curve":[]}', b"\xff" + raw):
        try:
            evaluate.parse(bad)
        except ValueError:
            continue
        raise AssertionError("invalid schema accepted")


def run(guess):
    boundary()
    gt = evaluate.read(ROOT / "tests/gt.json")
    x = np.array(gt).T / evaluate.SCALE
    demo = json.loads((ROOT / "environment/assets/demo.json").read_bytes())
    labels = np.array(demo["curve"])
    predicted = evaluate.read(guess)
    actual, other, _ = extract("chain")
    assert pack(actual["curve"]) == gt
    out = {
        "reference": evaluate.evaluate(gt, gt),
        "image_only": evaluate.evaluate(predicted, gt),
        "other_readout": evaluate.evaluate(pack(other), gt),
        "image_vs_other": evaluate.evaluate(predicted, pack(other)),
    }

    def check(name, z):
        out[name] = evaluate.evaluate(pack(z), gt)

    check("zero", np.zeros_like(x))
    check("copy_demo", labels)
    check("constant_demo", np.zeros_like(x) + labels.mean(0))
    check("steering_only", x * [1, 0])
    check("triggers_only", x * [0, 1])
    check("always_accelerate", np.column_stack([x[:, 0], np.ones(len(x))]))
    check("signs", np.sign(x))
    check("one_magnitude_per_track", np.sign(x) * np.sqrt((x*x).sum(0) / (x != 0).sum(0)))
    check("both_gates_below_total", x * .49)
    check("high_total_missing_gate", x * [1, .23] + [0, .60])
    check("quarters", np.round(x * 4) / 4)
    check("five_levels", np.round(x * 2) / 2)
    check("reversed_steering", x * [-1, 1])
    check("swapped_columns", x[:, ::-1])
    check("one_cell_late", np.vstack([x[0], x[:-1]]))
    for m in (2, 3, 5):
        for phase in range(m):
            ids = np.arange(phase, len(x), m)
            check(f"every_{m}_phase_{phase}",
                  np.stack([np.interp(np.arange(len(x)), ids, a[ids]) for a in x.T], axis=1))
    assert all(out[k]["reward"] for k in ("reference", "image_only", "other_readout",
                                          "image_vs_other", "quarters", "five_levels"))
    assert not any(out[k]["reward"] for k in ("zero", "copy_demo", "constant_demo", "signs",
                                              "steering_only", "triggers_only", "always_accelerate",
                                              "high_total_missing_gate", "both_gates_below_total"))
    low = out["both_gates_below_total"]
    assert low["steering"]["passed"] and low["triggers"]["passed"] and low["quality"] < .8
    high = out["high_total_missing_gate"]
    assert high["quality"] > .8 and not high["triggers"]["passed"]
    return out


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2, allow_nan=False))
