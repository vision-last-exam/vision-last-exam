"""Verifier regression suite for `trans-swir-drones-001`."""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_ROOT = Path(__file__).resolve().parents[1]
TEST_SH = TASK_ROOT / "tests" / "test.sh"
GT_PATH = TASK_ROOT / "tests" / "ground_truth.json"


def run_verifier(payload_bytes: bytes | None, symlink_target: Path | None = None) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "logs"
        ws.mkdir()
        lg.mkdir()
        ans = ws / "answer.json"
        if symlink_target is not None:
            os.symlink(symlink_target, ans)
        elif payload_bytes is not None:
            ans.write_bytes(payload_bytes)
        env = dict(os.environ)
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(lg)
        env["VLE_PYTHON"] = sys.executable
        proc = subprocess.run(["bash", str(TEST_SH)], env=env, capture_output=True, text=True)
        rew = int((lg / "reward.txt").read_text(encoding="utf-8").strip())
        rep = json.loads((lg / "report.json").read_text(encoding="utf-8"))
        return proc.returncode, rew, rep


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    valid_sub = {"clips": copy.deepcopy(gt["clips"])}
    tol = float(gt["pos_tol_px"])

    # 1. Exact GT -> reward 1
    rc, rew, rep = run_verifier(json.dumps(valid_sub).encode())
    assert rc == 0 and rew == 1, f"Exact GT failed: {rc}, {rew}, {rep}"

    # 2. Shifted within exact inclusive boundary (+20.0 px along x) -> reward 1
    b_ok = copy.deepcopy(valid_sub)
    b_ok["clips"]["clip_01"][0]["start"][0] = round(b_ok["clips"]["clip_01"][0]["start"][0] + tol, 6)
    rc, rew, rep = run_verifier(json.dumps(b_ok).encode())
    assert rc == 0 and rew == 1, f"Exact boundary +20.0 failed: {rc}, {rew}, {rep}"

    # 3. Shifted just outside boundary (+20.0001 px) -> reward 0 (no float/round drift!)
    b_bad = copy.deepcopy(valid_sub)
    b_bad["clips"]["clip_01"][0]["start"][0] = round(b_bad["clips"]["clip_01"][0]["start"][0] + tol + 1e-4, 6)
    rc, rew, rep = run_verifier(json.dumps(b_bad).encode())
    assert rc == 0 and rew == 0, f"Outside boundary +20.0001 passed: {rep}"

    # 4. Identity swap between two crossing drones in clip_01 -> reward 0
    swapped = copy.deepcopy(valid_sub)
    swapped["clips"]["clip_01"][0]["end"], swapped["clips"]["clip_01"][1]["end"] = (
        swapped["clips"]["clip_01"][1]["end"],
        swapped["clips"]["clip_01"][0]["end"],
    )
    rc, rew, rep = run_verifier(json.dumps(swapped).encode())
    assert rc == 0 and rew == 0, f"Identity swap passed: {rep}"

    # 4b. Reversed-ownership start positions within 20 px in clip_11 (tracks 3 & 4, 1-based) -> reward 0
    # Each point is <= 20 px from its assigned GT start, yet strictly closer to the OTHER drone's GT start.
    rev_own = copy.deepcopy(valid_sub)
    rev_own["clips"]["clip_11"][2]["start"] = [496.0, 166.0]
    rev_own["clips"]["clip_11"][3]["start"] = [495.0, 175.0]
    rc, rew, rep = run_verifier(json.dumps(rev_own).encode())
    assert rc == 0 and rew == 0, f"Reversed anchor ownership in clip_11 passed: {rep}"

    # 4c. Exact equidistant midpoint between clip_11 tracks 3 & 4 starts -> reward 0 (strictly closer required)
    mid_eq = copy.deepcopy(valid_sub)
    s3 = gt["clips"]["clip_11"][2]["start"]
    s4 = gt["clips"]["clip_11"][3]["start"]
    mid_eq["clips"]["clip_11"][2]["start"] = [round((s3[0] + s4[0]) / 2.0, 6), round((s3[1] + s4[1]) / 2.0, 6)]
    rc, rew, rep = run_verifier(json.dumps(mid_eq).encode())
    assert rc == 0 and rew == 0, f"Equidistant midpoint anchor ownership passed: {rep}"

    # 5. False positive on zero-drone negative clip_02 -> reward 0
    fp_neg = copy.deepcopy(valid_sub)
    fp_neg["clips"]["clip_02"] = [{"start": [100.0, 100.0], "mid": [200.0, 200.0], "end": [300.0, 300.0]}]
    rc, rew, rep = run_verifier(json.dumps(fp_neg).encode())
    assert rc == 0 and rew == 0, f"FP on negative clip passed: {rep}"

    # 6. Missing drone on clip_03 -> reward 0
    fn = copy.deepcopy(valid_sub)
    fn["clips"]["clip_03"].pop()
    rc, rew, rep = run_verifier(json.dumps(fn).encode())
    assert rc == 0 and rew == 0, f"FN passed: {rep}"

    # 7. Missing file, empty file, malformed JSON, wrong root -> rc=0, reward=0
    for name, data in [
        ("missing", None),
        ("empty", b""),
        ("truncated", b'{"clips": {'),
        ("null_root", b"null"),
        ("list_root", b"[]"),
        ("extra_top_key", json.dumps({**valid_sub, "extra": 1}).encode()),
    ]:
        rc, rew, rep = run_verifier(data)
        assert rc == 0 and rew == 0, f"Case {name} failed: rc={rc}, rew={rew}, rep={rep}"

    # 8. NaN / Infinity / -Infinity -> rc=0, reward=0
    for tok in ("NaN", "Infinity", "-Infinity"):
        raw = json.dumps(valid_sub).replace(str(valid_sub["clips"]["clip_01"][0]["start"][0]), tok, 1).encode()
        rc, rew, rep = run_verifier(raw)
        assert rc == 0 and rew == 0, f"Non-standard token {tok} failed: rc={rc}, rew={rew}"

    # 9. Duplicate top-level key & duplicate nested clip key & whitespace-colliding key -> rc=0, reward=0
    raw_valid = json.dumps(valid_sub)
    dup_top = ('{"clips": null, ' + raw_valid[1:]).encode()
    rc, rew, rep = run_verifier(dup_top)
    assert rc == 0 and rew == 0, f"Duplicate top-level key passed: {rep}"

    dup_nested = raw_valid.replace('"clip_01":', '"clip_01": [], "clip_01":', 1).encode()
    rc, rew, rep = run_verifier(dup_nested)
    assert rc == 0 and rew == 0, f"Duplicate nested key passed: {rep}"

    ws_col = raw_valid.replace('"clip_01":', '" clip_01 ": [], "clip_01":', 1).encode()
    rc, rew, rep = run_verifier(ws_col)
    assert rc == 0 and rew == 0, f"Whitespace-colliding key passed: {rep}"

    # 10. Boolean coordinate, 1e350 overflow, out-of-bounds coordinate, symlink, >1MiB -> rc=0, reward=0
    b_bool = copy.deepcopy(valid_sub)
    b_bool["clips"]["clip_01"][0]["start"][0] = True
    rc, rew, rep = run_verifier(json.dumps(b_bool).encode())
    assert rc == 0 and rew == 0, f"Boolean coord passed: {rep}"

    raw_huge = raw_valid.replace(str(valid_sub["clips"]["clip_01"][0]["start"][0]), "1e350", 1).encode()
    rc, rew, rep = run_verifier(raw_huge)
    assert rc == 0 and rew == 0, f"1e350 coord passed: {rep}"

    b_oob = copy.deepcopy(valid_sub)
    b_oob["clips"]["clip_01"][0]["start"][0] = 960.0
    rc, rew, rep = run_verifier(json.dumps(b_oob).encode())
    assert rc == 0 and rew == 0, f"OOB coord 960.0 passed: {rep}"

    rc, rew, rep = run_verifier(None, symlink_target=GT_PATH)
    assert rc == 0 and rew == 0, f"Symlink passed: {rep}"

    rc, rew, rep = run_verifier(b" " * (1_048_576 + 64))
    assert rc == 0 and rew == 0, f">1MiB file passed: {rep}"

    print("ALL 18 VERIFIER REGRESSION CHECKS PASSED!")


if __name__ == "__main__":
    main()
