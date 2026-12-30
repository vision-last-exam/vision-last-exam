#!/usr/bin/env python3
"""Deterministic unit & regression tests for `bio-clem-organelles-001` verifier."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT = json.loads((TASK_DIR / "tests" / "ground_truth.json").read_text(encoding="utf-8"))


def run_case(payload: bytes | str | None, *, symlink: bool = False) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory(dir="/dev/shm") as td:
        root = pathlib.Path(td)
        ws = root / "ws"
        logs = root / "logs"
        ws.mkdir()
        logs.mkdir()
        ans = ws / "answer.json"
        if symlink:
            target = ws / "real.json"
            target.write_text("{}", encoding="utf-8")
            ans.symlink_to(target)
        elif isinstance(payload, bytes):
            ans.write_bytes(payload)
        elif isinstance(payload, str):
            ans.write_text(payload, encoding="utf-8")

        env = {"PATH": "/usr/bin:/bin", "VLE_WORKSPACE_DIR": str(ws), "VLE_LOG_DIR": str(logs)}
        proc = subprocess.run(["bash", str(TEST_SH)], env=env, capture_output=True, text=True, check=False)
        rew = int((logs / "reward.txt").read_text(encoding="utf-8").strip())
        rep = json.loads((logs / "report.json").read_text(encoding="utf-8"))
        return proc.returncode, rew, rep


def oracle_dict() -> dict:
    return {
        "alignments": {
            pid: {
                "em_id": g["em_id"],
                "center": list(g["center"]),
                "flip": bool(g["flip"]),
                "angle_deg": float(g["angle_deg"]),
            }
            for pid, g in GT["alignments"].items()
        }
    }


def main() -> int:
    # 1. Exact oracle -> reward 1
    rc, rew, rep = run_case(json.dumps(oracle_dict()))
    assert rc == 0 and rew == 1 and rep["joint_correct"] == len(GT["alignments"]), (rc, rew, rep)

    # 2. Boundary inclusive: exactly +18.0 px center error & exactly +15.0 deg circular wrap -> reward 1
    d = oracle_dict()
    p0 = sorted(d["alignments"])[0]
    cx, cy = d["alignments"][p0]["center"]
    d["alignments"][p0]["center"] = [cx + (18.0 if cx + 18.0 <= 224.0 else -18.0), cy]
    d["alignments"][p0]["angle_deg"] = (d["alignments"][p0]["angle_deg"] + 15.0) % 360.0
    rc, rew, rep = run_case(json.dumps(d))
    assert rc == 0 and rew == 1, f"Inclusive boundary failed: {rep}"

    # 3. Just outside center tolerance (+18.05 px) -> reward 0
    d = oracle_dict()
    cx, cy = d["alignments"][p0]["center"]
    d["alignments"][p0]["center"] = [cx + (18.05 if cx + 18.05 <= 224.0 else -18.05), cy]
    rc, rew, rep = run_case(json.dumps(d))
    assert rc == 0 and rew == 0 and rep["joint_correct"] == len(GT["alignments"]) - 1, rep

    # 4. Just outside angle tolerance (+15.05 deg) -> reward 0
    d = oracle_dict()
    d["alignments"][p0]["angle_deg"] = (d["alignments"][p0]["angle_deg"] + 15.05) % 360.0
    rc, rew, rep = run_case(json.dumps(d))
    assert rc == 0 and rew == 0 and rep["joint_correct"] == len(GT["alignments"]) - 1, rep

    # 5. Wrong chirality flip on 1 item -> reward 0
    d = oracle_dict()
    d["alignments"][p0]["flip"] = not d["alignments"][p0]["flip"]
    rc, rew, rep = run_case(json.dumps(d))
    assert rc == 0 and rew == 0 and rep["joint_correct"] == len(GT["alignments"]) - 1, rep

    # 6. Duplicate em_id (broken bijection) -> reward 0, invalid
    d = oracle_dict()
    p1 = sorted(d["alignments"])[1]
    d["alignments"][p1]["em_id"] = d["alignments"][p0]["em_id"]
    rc, rew, rep = run_case(json.dumps(d))
    assert rc == 0 and rew == 0 and rep["valid"] is False, rep

    # 7. Bool disguised as number / int disguised as bool -> reward 0
    d = oracle_dict()
    d["alignments"][p0]["angle_deg"] = True
    rc, rew, rep = run_case(json.dumps(d))
    assert rc == 0 and rew == 0 and rep["valid"] is False, rep

    d = oracle_dict()
    d["alignments"][p0]["flip"] = 1
    rc, rew, rep = run_case(json.dumps(d))
    assert rc == 0 and rew == 0 and rep["valid"] is False, rep

    # 8. NaN / Infinity / Duplicate keys / Surrogate / Huge 400-digit int / Symlink / Missing / Empty
    base = json.dumps(oracle_dict())
    rc, rew, _ = run_case(base.replace("false", "NaN", 1))
    assert rc == 0 and rew == 0
    rc, rew, _ = run_case('{"alignments": null, "alignments": ' + json.dumps(oracle_dict()["alignments"]) + "}")
    assert rc == 0 and rew == 0
    rc, rew, _ = run_case(base.replace(f'"{p0}"', '"\\ud800"', 1))
    assert rc == 0 and rew == 0
    d = oracle_dict()
    s_huge = json.dumps(d).replace(str(d["alignments"][p0]["angle_deg"]), "9" * 400, 1)
    rc, rew, _ = run_case(s_huge)
    assert rc == 0 and rew == 0
    rc, rew, _ = run_case(None, symlink=True)
    assert rc == 0 and rew == 0
    rc, rew, _ = run_case(None)
    assert rc == 0 and rew == 0
    rc, rew, _ = run_case("")
    assert rc == 0 and rew == 0

    print("ALL 15 VERIFIER REGRESSION TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
