"""Offline native replay, schema probes, occlusion audit and cue controls."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
import invert  # noqa: E402


def run(work, logs):
    env = dict(os.environ, VLE_PYTHON=sys.executable,
               VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(logs))
    answer = work / "answer.json"
    truth = json.loads((TASK / "tests/gt.json").read_text())
    checks = {}

    def grade(label, expected, value=None, valid=None):
        if value is not None:
            answer.write_bytes(value if isinstance(value, bytes) else json.dumps(value).encode())
        if logs.exists():
            shutil.rmtree(logs)
        subprocess.run([TASK / "tests/test.sh"], env=env, check=True)
        reward = (logs / "reward.txt").read_text().strip()
        report = json.loads((logs / "report.json").read_text())
        assert reward == str(expected) and report["reward"] == expected, (label, report)
        assert valid is None or report["valid"] is valid
        checks[label] = report

    grade("nop", 0)
    subprocess.run([TASK / "solution/solve.sh"], env=env, check=True)
    grade("oracle", 1)
    solved = json.loads(answer.read_text())
    key = next(iter(truth))
    row = truth[key]
    raw = json.dumps(truth).encode()
    prefixed = b'{"P01":' + json.dumps(row).encode() + b"," + raw[1:]
    invalid = {
        "empty": b"", "truncated": b"{", "encoding": b"\xff", "null": b"null",
        "scalar": b"0", "list": b"[]", "empty_object": {}, "duplicate": prefixed,
        "escaped_duplicate": prefixed.replace(b"P01", b"P0\\u0031", 1),
        "whitespace": raw.replace(b"P01", b"P01 "), "collision": {**truth, " P01": row},
        "extra": {**truth, "P25": row}, "missing": dict(list(truth.items())[1:]),
        "nested_duplicate": b'{"P01":{"a":0,"a":0}}',
        "nested_padding": b'{"P01":{" a":0}}', "null_row": {**truth, key: None},
        "short": {**truth, key: row[:3]}, "long": {**truth, key: row + [1]},
        "object_row": {**truth, key: {"z": row[0]}},
    }
    for name, bad in invalid.items():
        grade(name, 0, bad, False)
    for label, value in [("bool", True), ("float", float(row[0])), ("string", str(row[0])),
                         ("negative", -1), ("high", 16), ("null_value", None),
                         ("nan", np.nan), ("inf", np.inf), ("negative_inf", -np.inf)]:
        grade(label, 0, {**truth, key: [value, *row[1:]]}, False)
    grade("exponent", 0, raw.replace(b"[" + str(row[0]).encode() + b",",
                                    b"[" + str(row[0]).encode() + b"e0,", 1), False)
    grade("depth", 0, {**truth, key: [row[0] + 1, *row[1:]]}, True)
    grade("band_range", 0, {**truth, key: [*row[:3], 4096]}, False)
    for delta in [-25, -24, 24, 25]:
        adjusted = {k: [r[0], *(x + delta for x in r[1:])] for k, r in truth.items()}
        if abs(delta) > 24:
            adjusted = {**truth, key: [*row[:3], row[3] + delta]}
        grade(f"boundary_{delta}", int(abs(delta) == 24), adjusted, True)

    sites, images, shears, weights, group = invert.load(work)
    data = np.array([truth[k] for k in sites])
    error = np.abs(np.array([solved[k] for k in sites]) - data)
    measured, separate, joint = invert.observations(sites, images, shears, weights, group)
    idx = np.arange(len(sites)), data[:, 0]
    target = data[:, 1:] @ weights[group].T
    assert np.all(measured[idx] + 7 >= target)
    hidden = np.sum(measured[idx] > target, axis=1)
    guarded, evidence = invert.infer(measured, joint, weights, group, guard=48)
    assert np.array_equal(np.array(guarded)[:, 0], data[:, 0])
    assert evidence[:, 0].min() > 77 and evidence[:, 1].max() < 15.01
    assert hidden.min() >= 11 and error[:, 1:].max() <= 8
    certificates = {
        k: {"total_gap": round(float(e[0]), 4), "max_band_span": round(float(e[1]), 4),
            "forced_mixtures": int(e[2]), "occluded_views": int(h), "max_error": int(err[1:].max())}
        for k, e, h, err in zip(sites, evidence, hidden, error)
    }

    def baseline(name, rows):
        rows = np.asarray(rows).astype(int)
        grade(name, 0, dict(zip(sites, rows.tolist())), True)
        checks[name]["correct_depths"] = int((rows[:, 0] == data[:, 0]).sum())

    baseline("text_only", [[7, 2048, 2048, 2048]] * len(sites))
    for name, altered in [("erased", np.full_like(images, 8192)),
                          ("spatial_shuffle", np.roll(images, (17, 31), axis=(1, 2)))]:
        m, _, margins = invert.observations(sites, altered, shears, weights, group)
        guess, ev = invert.infer(m, margins, weights, group)
        baseline(name, guess)
        checks[name]["certified"] = int(((ev[:, 0] > 0) & (ev[:, 1] <= 46)).sum())

    # A minimum per spectral family is an upper bound, not a measurement.
    minima = np.stack([measured[..., group == g].min(-1) + 3.5 for g in range(len(weights))], -1)
    estimate = minima @ np.linalg.pinv(weights).T
    for name, z in [("min_lstsq", estimate.sum(2).argmax(1)), ("known_depth_lstsq", idx[1])]:
        spectrum = np.clip(np.rint(estimate[idx[0], z]), 0, 4095)
        baseline(name, np.c_[z, spectrum])
    for name, margins in [("upper_only", np.zeros_like(joint)), ("same_mixture", separate)]:
        pred, info = invert.infer(measured, margins, weights, group)
        baseline(name, np.c_[np.array(pred)[:, 0], np.rint(info[:, 3:])])
        checks[name]["certified"] = int(((info[:, 0] > 0) & (info[:, 1] <= 46)).sum())
    return {"checks": checks, "guarded_certificates": certificates}


def main():
    with tempfile.TemporaryDirectory(dir=TASK / "authoring") as folder:
        work = Path(folder) / "workspace"
        shutil.copytree(TASK / "environment/assets", work)
        results = run(work, Path(folder) / "logs")
    path = TASK / "authoring/results.json"
    if sys.argv[1:] == ["--save"]:
        path.write_text(json.dumps(results, indent=2) + "\n")
    elif path.exists():
        assert json.loads(path.read_text()) == results
    print(len(results["checks"]), "native verifier cases passed")
    print({k: v for k, v in results["checks"].items() if v["valid"] and "boundary" not in k})
    certs = list(results["guarded_certificates"].values())
    print("min gap", min(r["total_gap"] for r in certs), "max span", max(r["max_band_span"] for r in certs),
          "max error", max(r["max_error"] for r in certs), "occluded", sum(r["occluded_views"] for r in certs))


if __name__ == "__main__":
    main()
