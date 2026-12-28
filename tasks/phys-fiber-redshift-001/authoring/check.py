"""Offline entrypoint tests and counterfactual reductions, never copied to the image."""
from decimal import Decimal, localcontext
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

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
    assert len(files) == 16
    total = 0
    for file in files:
        blob = file.read_bytes()
        total += len(blob)
        assert blob[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">IIBB", blob[16:26]) == (216, 3840, 16, 0)
        i = 8
        while i < len(blob):
            size, tag = struct.unpack(">I4s", blob[i:i+8])
            assert tag in (b"IHDR", b"IDAT", b"IEND")
            i += size + 12
        assert i == len(blob) and tag == b"IEND"
    assert total <= 30 * 2**20
    print(f"16 PNGs, IHDR/IDAT/IEND only, {total} bytes")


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
    errors = [abs(Decimal(str(oracle[k])) - z) for k, z in TRUTH.items()]
    print(f"nop=0 oracle=1; max |dz|={max(errors)} median={np.median(errors)}")

    k = inv.TARGETS[0]
    rest = json.dumps({a: b for a, b in oracle.items() if a != k})

    def submit(token):
        return '{"' + k + '":' + token + ',' + rest[1:]

    invalid = [b"\xff", "", "{", "[]", "null", "{}", rest, submit("0.3") + "x",
               json.dumps(dict(oracle, extra=1)), b" " * 65537,
               "[" * 2000 + "]" * 2000]
    for key in [k, " " + k, k + " "]:
        invalid.append('{"' + key + '":' + str(oracle[k]) + ',' + json.dumps(oracle)[1:])
    for token in ["true", "false", "null", "NaN", "Infinity", "-Infinity", "1e999",
                  "1e999999999999999999999", "[]", "{}", json.dumps(str(oracle[k]))]:
        invalid.append(submit(token))
    for bad in invalid:
        grade(0, bad)
    with localcontext() as ctx:
        ctx.prec = 100
        for direction in [-1, 1]:
            edge = TRUTH[k] + direction * EPS
            grade(1, submit(str(edge)))
            grade(1, submit(str(edge - direction * Decimal("1e-58"))))
            grade(0, submit(str(edge + direction * Decimal("1e-58"))))
    print(f"{len(invalid)} malformed/wrong inputs and 6 precision checks passed")
    return oracle, grade


def controls(oracle, grade):
    def assess(name, predictions):
        hits = sum(abs(Decimal(str(predictions[k])) - z) <= EPS for k, z in TRUTH.items())
        grade(int(name == "12-bit"), json.dumps(predictions))
        print(f"{name}: {hits}/24, reward={int(hits == len(TRUTH))}")

    def reduced_read(assets, field, arm, kind):
        with inv.Image.open(assets / f"{field}_{arm}_{kind}.png") as im:
            code = np.rint(np.asarray(im, float) / 16) * 16
            return 8 * np.sinh((code - 24576) / 4000)

    labels = inv.TARGETS
    assess("text only: prior midpoint", dict.fromkeys(labels, 0.275))
    assess("cyclic fiber reassignment", dict(zip(labels, (oracle[k] for k in labels[1:] + labels[:1]))))
    alternatives = {m: {} for m in ("emission", "absorption", "blue", "red", "scrambled",
                                     "strongest-is-OIII", "straight", "linear", "unmasked", "raw", "12-bit")}
    rng = np.random.default_rng(253)
    margins = []
    outside = []
    stellar = []
    for field in "ABCD":
        arrays = {m: inv.spectra(ASSETS, field, m)
                  for m in ("full", "straight", "linear", "unmasked", "raw")}
        with patch.object(inv, "read", reduced_read):
            arrays["12-bit"] = inv.spectra(ASSETS, field)
        for key in labels:
            if key[0] != field:
                continue
            i = int(key[1:])
            data = arrays["full"][i]
            s = inv.score(data)
            peak = s.argmax()
            assert inv.Z[peak] == oracle[key]
            z = float(TRUTH[key])
            outside.append((s[peak] - s[np.abs(inv.Z - z) > float(EPS)].max(), key))
            if inv.score(data, "absorption").max() == s[peak]:
                indices = np.searchsorted(inv.WAVE, np.array(inv.STARS[0][0][:6]) * (1 + z) / .99994)
                stellar.extend(data[indices])
            # Independent peaks only, not shoulders of the same line.
            local = inv.find_peaks(s)[0]
            remote = local[np.abs(inv.Z[local] - inv.Z[peak]) > .0015]
            runner = remote[s[remote].argmax()]
            margins.append((s[peak] - s[runner], key, inv.Z[runner]))
            for mode, values in alternatives.items():
                vec = arrays.get(mode, arrays["full"])[i]
                if mode == "blue":
                    vec = np.where(inv.WAVE < 5710, vec, 0)
                if mode == "red":
                    vec = np.where(inv.WAVE >= 5710, vec, 0)
                if mode == "scrambled":
                    vec = rng.permutation(vec)
                if mode == "strongest-is-OIII":
                    values[key] = float(inv.WAVE[inv.smooth(vec, 3).argmax()] * .99994/5008.2 - 1)
                else:
                    values[key] = float(inv.Z[inv.score(vec, mode).argmax()])
    margin, key, z = min(margins)
    print(f"smallest separated peak gap={margin:.5f} on {key}; runner z={z:.5f}")
    print(f"minimum gap outside acceptance={min(outside)[0]:.5f} on {min(outside)[1]}")
    print(f"stellar winners={len(stellar)//6}; {sum(abs(v)<1 for v in stellar)}/{len(stellar)} "
          "individual central samples below one local scale in magnitude")
    for name, predictions in alternatives.items():
        assess(name, predictions)


if __name__ == "__main__":
    media()
    with TemporaryDirectory(dir=sys.argv[1] if len(sys.argv) > 1 else None) as tmp:
        controls(*run(Path(tmp)))
