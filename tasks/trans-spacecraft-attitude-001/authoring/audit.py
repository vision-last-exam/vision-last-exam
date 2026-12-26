"""Regenerate the offline evidence file. Requires ffprobe and the solver dependencies."""

import argparse
import hashlib
import itertools
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import PIL
import scipy
from check_verifier import ROOT
from PIL import Image

import baselines

AUTH = ROOT / "authoring"
ASSETS = ROOT / "environment/assets"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def media():
    pngs = sorted(ASSETS.glob("*.png"))
    assert [p.name for p in pngs] == [f"{i:03d}.png" for i in range(54)]
    assert set(ASSETS.iterdir()) == set(pngs + [ASSETS / "calibration.json"])
    total = sum(p.stat().st_size for p in ASSETS.iterdir())
    pixels = 0
    for p in pngs:
        with Image.open(p) as im:
            assert (
                im.size == (592, 144)
                and im.mode == "L"
                and not im.getexif()
                and not im.info
            )
            pixels += len(im.tobytes())
        data = p.read_bytes()
        offset = 8
        chunks = []
        while offset < len(data):
            size = struct.unpack_from(">I", data, offset)[0]
            chunks.append(data[offset + 4 : offset + 8])
            offset += size + 12
        assert offset == len(data) and set(chunks) == {b"IHDR", b"IDAT", b"IEND"}
        info = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "stream_tags:format_tags",
                    "-of",
                    "json",
                    str(p),
                ]
            )
        )
        assert not any(x.get("tags") for x in [info["format"]] + info["streams"])
    decoded = pixels + (ASSETS / "calibration.json").stat().st_size
    assert max(total, decoded) <= 24 * 1024**2
    return {
        "images": len(pngs),
        "asset_bytes": total,
        "decoded_gray_bytes_plus_calibration": decoded,
        "png_chunk_types": ["IHDR", "IDAT", "IEND"],
        "ffprobe_tags": 0,
        "exif": 0,
    }


def distances(truth, answer, details):
    top = json.loads((ASSETS / "calibration.json").read_text())["top"]
    count = hidden = 0
    for r, t, lo, d in zip(answer, truth, top, details):
        assert r["profile"] == t["profile"] and d["relative_gap"] > 0
        err = np.square(np.array(r["xy"]) - np.array(t["xy"])).sum(1)
        d["rms_px"] = float(np.sqrt(err.mean()))
        d["peak_px"] = float(np.sqrt(err.max()))
        count += len(err)
        hidden += sum(not lo <= y < lo + 144 for _, y in t["xy"])
    # Triangle inequality gives disjoint acceptance regions if either metric
    # exceeds twice its allowed error. Profiles themselves must match exactly.
    pairs = []
    for i, j in itertools.combinations(range(len(truth)), 2):
        x, y = truth[i], truth[j]
        if x["profile"] != y["profile"]:
            continue
        sq = np.square(np.array(x["xy"]) - np.array(y["xy"])).sum(1)
        rms, peak = float(np.sqrt(sq.mean())), float(np.sqrt(sq.max()))
        pairs.append((max(rms / 8, peak / 16), i, j, rms, peak))
    ratio, i, j, rms, peak = min(pairs)
    assert ratio > 1
    return {
        "landmarks": count,
        "outside_strip": hidden,
        "same_profile_pairs": len(pairs),
        "nearest_pair": {
            "indices": [i, j],
            "rms_px": rms,
            "peak_px": peak,
            "max_of_rms_over_8_and_peak_over_16": ratio,
        },
        "min_relative_gap": min(d["relative_gap"] for d in details),
        "min_absolute_gap": min(d["score"] - d["runner_score"] for d in details),
        "min_other_profile_relative_gap": min(
            1 - d["other_profile_score"] / d["score"] for d in details
        ),
        "max_rms_px": max(d["rms_px"] for d in details),
        "max_peak_px": max(d["peak_px"] for d in details),
        "runner_rule": "Highest-scoring refined alternative differing in profile, origin by >16 px or roll by >9 degrees. Gap is (best - runner) / best.",
        "per_frame": details,
    }


def shell_runs(python, ws, logs, predictions):
    env = dict(
        os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(logs), VLE_PYTHON=python
    )
    answer = ws / "answer.json"

    def run():
        subprocess.run(
            ["bash", str(ROOT / "tests/test.sh")],
            env=env,
            check=True,
            capture_output=True,
        )
        record = json.loads((logs / "report.json").read_text())
        assert (logs / "reward.txt").read_bytes() == f"{record['reward']}\n".encode()
        assert {p.name for p in logs.iterdir()} == {"report.json", "reward.txt"}
        return record

    answer.unlink(missing_ok=True)
    records = {"nop": run()}
    subprocess.run(["bash", str(ROOT / "solution/solve.sh")], env=env, check=True)
    assert sha(answer) == sha(ROOT / "tests/gt.json")
    records["oracle"] = run()
    for name, p in predictions.items():
        shutil.copyfile(p, answer)
        records[name] = run()
    for name, r in records.items():
        assert r["reward"] == int(name in ("oracle", "reference")), (name, r)
    return records


def audit(args, tmp):
    evidence = {
        "media": media(),
        "versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "Pillow": PIL.__version__,
            "OpenCV": cv2.__version__,
        },
    }
    ws = tmp / "workspace"
    logs = tmp / "logs"
    shutil.copytree(ASSETS, ws)
    script = tmp / "reference_solver.py"
    shutil.copyfile(AUTH / script.name, script)
    subprocess.run(
        [
            sys.executable,
            "-I",
            str(script),
            "--workspace",
            str(ws),
            "--diagnostics",
            str(tmp / "fits.json"),
        ],
        check=True,
        cwd=tmp,
    )
    ref = tmp / "reference.json"
    shutil.move(ws / "answer.json", ref)
    truth = json.loads((ROOT / "tests/gt.json").read_text())["frames"]
    evidence["geometry"] = distances(
        truth,
        json.loads(ref.read_text())["frames"],
        json.loads((tmp / "fits.json").read_text()),
    )
    out = tmp / "predictions"
    baselines.run(ws, out)
    predictions = {p.stem: p for p in sorted(out.glob("*.json"))}
    assert len(predictions) >= 8
    predictions["reference"] = ref
    evidence["predictions_sha256"] = {k: sha(p) for k, p in predictions.items()}
    tested = []
    for python in [sys.executable] + args.also_python:
        version = subprocess.check_output(
            [python, "-c", "import platform; print(platform.python_version())"],
            text=True,
        ).strip()
        records = shell_runs(python, ws, logs, predictions)
        cases = json.loads(
            subprocess.check_output([python, "-B", str(AUTH / "check_verifier.py")])
        )
        if tested:
            assert evidence["shell"] == records and evidence["boundary_tests"] == cases
        evidence.update(shell=records, boundary_tests=cases)
        tested.append(version)
    evidence["verified_python"] = tested
    evidence["sha256"] = {
        str(p.relative_to(ROOT)): sha(p)
        for p in sorted(ROOT.rglob("*"))
        if p.is_file()
        and p.suffix in {".png", ".py", ".sh", ".toml", ".json"}
        and p.name != "uniqueness_audit.json"
        or p
        in [ROOT / "NOTICE", ROOT / "instruction.md", ROOT / "environment/Dockerfile"]
    }
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--also-python",
        action="append",
        default=[],
        help="additional Python for verifier runs",
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        result = audit(args, Path(d))
    (AUTH / "uniqueness_audit.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print(result["media"], result["verified_python"])
    for name, rec in result["shell"].items():
        print(name, rec.get("correct", 0), rec["reward"])
