#!/usr/bin/env python3
"""Verifier regression tests for `med-mri-oblique-001`."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from decimal import Decimal

TASK = pathlib.Path(__file__).resolve().parents[1]
TEST_SH = TASK / "tests" / "test.sh"
GT = json.loads((TASK / "tests" / "ground_truth.json").read_text(encoding="utf-8"))


def run_case(payload_text: str | bytes | None, *, symlink: bool = False, extra_size: bool = False) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        ws = root / "workspace"
        logs = root / "logs"
        ws.mkdir()
        ans = ws / "answer.json"
        if symlink:
            target = root / "real.json"
            target.write_text(json.dumps(GT), encoding="utf-8")
            ans.symlink_to(target)
        elif extra_size:
            ans.write_bytes(b" " * (1024 * 1024 + 5) + json.dumps(GT).encode("utf-8"))
        elif payload_text is not None:
            if isinstance(payload_text, bytes):
                ans.write_bytes(payload_text)
            else:
                ans.write_text(payload_text, encoding="utf-8")
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(logs)
        env["VLE_PYTHON"] = os.path.abspath(sys.executable)
        res = subprocess.run(["bash", str(TEST_SH)], env=env)
        assert res.returncode == 0, f"Verifier exited non-zero: {res.returncode}"
        rw = int((logs / "reward.txt").read_text(encoding="utf-8").strip())
        rep = json.loads((logs / "report.json").read_text(encoding="utf-8"))
        return rw, rep


def main() -> None:
    tests_run = 0

    # 1. Exact GT passes
    rw, rep = run_case(json.dumps(GT))
    assert rw == 1 and rep["valid"] and rep["full_correct"] == 16
    tests_run += 1

    # 2. Exact inclusive boundary (+10.0 deg) passes with zero float drift
    c = copy.deepcopy(GT)
    a0 = Decimal(str(c["scans"]["scan_01"]["anterior_angle_deg"]))
    c["scans"]["scan_01"]["anterior_angle_deg"] = float((a0 + Decimal("10.0")) % Decimal("360"))
    rw, rep = run_case(json.dumps(c))
    assert rw == 1 and rep["full_correct"] == 16
    tests_run += 1

    # 3. Exact inclusive boundary (-10.0 deg) passes
    c = copy.deepcopy(GT)
    c["scans"]["scan_01"]["anterior_angle_deg"] = float((a0 - Decimal("10.0")) % Decimal("360"))
    rw, rep = run_case(json.dumps(c))
    assert rw == 1
    tests_run += 1

    # 4. Just outside boundary (+10.1 deg) fails
    c = copy.deepcopy(GT)
    c["scans"]["scan_01"]["anterior_angle_deg"] = float((a0 + Decimal("10.1")) % Decimal("360"))
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and rep["valid"] and rep["angle_correct"] == 15 and rep["full_correct"] == 15
    tests_run += 1

    # 5. Circular wrap-around around 0/360 (test near-0/360 scan dynamically)
    c = copy.deepcopy(GT)
    a0_wrap = Decimal("5.9")
    # Pick a scan near 0/360 if any, else test scan_01 crossing 360->0 or 0->360
    wrap_sid = min(GT["scans"], key=lambda k: min(float(GT["scans"][k]["anterior_angle_deg"]), 360.0 - float(GT["scans"][k]["anterior_angle_deg"])))
    aw = Decimal(str(GT["scans"][wrap_sid]["anterior_angle_deg"]))
    step_dir = Decimal("-10.0") if aw < Decimal("180") else Decimal("10.0")
    c["scans"][wrap_sid]["anterior_angle_deg"] = float((aw + step_dir + Decimal("360")) % Decimal("360"))
    rw, rep = run_case(json.dumps(c))
    assert rw == 1
    tests_run += 1

    # 6. Circular wrap-around just outside (10.1 deg) fails
    c = copy.deepcopy(GT)
    step_out = Decimal("-10.1") if aw < Decimal("180") else Decimal("10.1")
    c["scans"][wrap_sid]["anterior_angle_deg"] = float((aw + step_out + Decimal("360")) % Decimal("360"))
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and rep["valid"] and rep["angle_correct"] == 15
    tests_run += 1

    # 7. Single patient_id 2-cycle swap fails
    c = copy.deepcopy(GT)
    c["scans"]["scan_01"]["patient_id"], c["scans"]["scan_02"]["patient_id"] = (
        c["scans"]["scan_02"]["patient_id"],
        c["scans"]["scan_01"]["patient_id"],
    )
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and rep["valid"] and rep["id_correct"] == 14
    tests_run += 1

    # 8. Duplicate patient_id violates bijection (invalid)
    c = copy.deepcopy(GT)
    c["scans"]["scan_02"]["patient_id"] = c["scans"]["scan_01"]["patient_id"]
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 9. Single wrong superior_quadrant fails
    c = copy.deepcopy(GT)
    c["scans"]["scan_01"]["superior_quadrant"] = "bottom_left" if c["scans"]["scan_01"]["superior_quadrant"] != "bottom_left" else "bottom_right"
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and rep["valid"] and rep["quad_correct"] == 15 and rep["full_correct"] == 15
    tests_run += 1

    # 10. Invalid superior_quadrant enum rejected
    c = copy.deepcopy(GT)
    c["scans"]["scan_01"]["superior_quadrant"] = "upper_left"
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 11. Angle == 360.0 rejected (must be in [0, 360))
    c = copy.deepcopy(GT)
    c["scans"]["scan_08"]["anterior_angle_deg"] = 360.0
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 12. Negative angle rejected
    c = copy.deepcopy(GT)
    c["scans"]["scan_08"]["anterior_angle_deg"] = -1.0
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 13. Boolean for angle rejected
    c = copy.deepcopy(GT)
    c["scans"]["scan_08"]["anterior_angle_deg"] = True
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 14. String for angle rejected
    c = copy.deepcopy(GT)
    c["scans"]["scan_08"]["anterior_angle_deg"] = "5.9"
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 15. Missing scan key rejected
    c = copy.deepcopy(GT)
    del c["scans"]["scan_16"]
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 16. Extra top-level key rejected
    c = copy.deepcopy(GT)
    c["extra"] = 1
    rw, rep = run_case(json.dumps(c))
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 17. Duplicate JSON key rejected
    raw = json.dumps(GT)
    dup = raw[:-1] + ', "scans": {}}'
    rw, rep = run_case(dup)
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 18. Whitespace-colliding key rejected
    raw = json.dumps(GT).replace('"scan_01"', '"scan_01 "')
    rw, rep = run_case(raw)
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 19. NaN constant rejected
    raw = json.dumps(GT).replace(str(GT["scans"]["scan_01"]["anterior_angle_deg"]), "NaN", 1)
    rw, rep = run_case(raw)
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 20. Symlink rejected
    rw, rep = run_case(None, symlink=True)
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 21. Oversized file (> 1 MiB) rejected
    rw, rep = run_case(None, extra_size=True)
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    # 22. Missing file rejected
    rw, rep = run_case(None)
    assert rw == 0 and not rep["valid"]
    tests_run += 1

    print(f"ALL {tests_run} VERIFIER REGRESSION TESTS PASSED!")


if __name__ == "__main__":
    main()
