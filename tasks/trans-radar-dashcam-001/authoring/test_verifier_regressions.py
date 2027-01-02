#!/usr/bin/env python3
"""Unit regression suite for trans-radar-dashcam-001 verifier (tests/evaluate.py & tests/test.sh)."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_case(raw_text: str | None, tmp_root: Path) -> tuple[int, str, dict]:
    ws = tmp_root / "ws"
    lg = tmp_root / "logs"
    ws.mkdir(parents=True, exist_ok=True)
    lg.mkdir(parents=True, exist_ok=True)
    ans = ws / "answer.json"
    if raw_text is not None:
        ans.write_text(raw_text, encoding="utf-8")
    elif ans.exists():
        ans.unlink()
    env = dict(os.environ)
    env["VLE_WORKSPACE_DIR"] = str(ws)
    env["VLE_LOG_DIR"] = str(lg)
    proc = subprocess.run(["bash", str(TEST_SH)], env=env, capture_output=True, text=True, timeout=30)
    rew = (lg / "reward.txt").read_text(encoding="utf-8").strip() if (lg / "reward.txt").exists() else ""
    rep = json.loads((lg / "report.json").read_text(encoding="utf-8")) if (lg / "report.json").exists() else {}
    return proc.returncode, rew, rep


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    base = {"alignments": copy.deepcopy(gt["alignments"])}
    tol = float(gt["tolerance"]["heading_deg"])

    cases: list[tuple[str, str | None, str, dict]] = []

    # 1. Exact GT passes
    cases.append(("exact_oracle", json.dumps(base), "1", {"joint_correct": 12}))

    # 2. Boundary inside tolerance (11.999 deg) passes
    b_in = copy.deepcopy(base)
    b_in["alignments"]["cam_01"]["heading_deg"] = (b_in["alignments"]["cam_01"]["heading_deg"] + tol - 0.001) % 360.0
    cases.append(("boundary_inside_tol", json.dumps(b_in), "1", {"joint_correct": 12}))

    # 3. Boundary outside tolerance (12.001 deg) fails
    b_out = copy.deepcopy(base)
    b_out["alignments"]["cam_01"]["heading_deg"] = (b_out["alignments"]["cam_01"]["heading_deg"] + tol + 0.001) % 360.0
    cases.append(("boundary_outside_tol", json.dumps(b_out), "0", {"joint_correct": 11}))

    # 4. Circular wrap-around near 0/360 passes cleanly
    b_wrap = copy.deepcopy(base)
    # Shift cam_01 to 359.5 if gt near 0, or test exact 360.0 when gt <= 12.0; pick general wrap check:
    h0 = b_wrap["alignments"]["cam_01"]["heading_deg"]
    b_wrap["alignments"]["cam_01"]["heading_deg"] = (h0 - 11.5) % 360.0
    cases.append(("wrap_minus_11_5", json.dumps(b_wrap), "1", {"joint_correct": 12}))

    # 5. Swap two radar IDs -> fails bijection/ID
    b_swap = copy.deepcopy(base)
    b_swap["alignments"]["cam_01"]["radar_id"], b_swap["alignments"]["cam_02"]["radar_id"] = (
        b_swap["alignments"]["cam_02"]["radar_id"],
        b_swap["alignments"]["cam_01"]["radar_id"],
    )
    cases.append(("swap_two_ids", json.dumps(b_swap), "0", {"id_correct": 10}))

    # 6. Duplicate radar_id (breaks bijection)
    b_dup_rid = copy.deepcopy(base)
    b_dup_rid["alignments"]["cam_02"]["radar_id"] = b_dup_rid["alignments"]["cam_01"]["radar_id"]
    cases.append(("duplicate_radar_id", json.dumps(b_dup_rid), "0", {"valid_bijection": False}))

    # 7. Missing camera key
    b_miss = copy.deepcopy(base)
    del b_miss["alignments"]["cam_12"]
    cases.append(("missing_cam_key", json.dumps(b_miss), "0", {}))

    # 8. Extra camera key
    b_extra = copy.deepcopy(base)
    b_extra["alignments"]["cam_13"] = {"radar_id": "radar_01", "heading_deg": 0.0}
    cases.append(("extra_cam_key", json.dumps(b_extra), "0", {}))

    # 9. Extra top-level key
    b_top = copy.deepcopy(base)
    b_top["extra"] = 1
    cases.append(("extra_top_key", json.dumps(b_top), "0", {}))

    # 10. Duplicate top-level JSON key
    dup_top = '{"alignments": null, "alignments": ' + json.dumps(base["alignments"]) + "}"
    cases.append(("duplicate_top_json_key", dup_top, "0", {}))

    # 11. Duplicate nested JSON key
    items = list(base["alignments"].items())
    k0, v0 = items[0]
    inner = ", ".join([f"{json.dumps(k0)}: null"] + [f"{json.dumps(k)}: {json.dumps(v)}" for k, v in items])
    cases.append(("duplicate_nested_json_key", '{"alignments": {' + inner + "}}", "0", {}))

    # 12. NaN numeric constant rejected
    nan_txt = json.dumps(base).replace(str(base["alignments"]["cam_01"]["heading_deg"]), "NaN", 1)
    cases.append(("nan_constant", nan_txt, "0", {}))

    # 13. Infinity numeric constant rejected
    inf_txt = json.dumps(base).replace(str(base["alignments"]["cam_01"]["heading_deg"]), "Infinity", 1)
    cases.append(("infinity_constant", inf_txt, "0", {}))

    # 14. Boolean heading rejected
    b_bool = copy.deepcopy(base)
    b_bool["alignments"]["cam_01"]["heading_deg"] = True
    cases.append(("bool_heading", json.dumps(b_bool), "0", {}))

    # 15. Out-of-range heading (-5.0) rejected
    b_neg = copy.deepcopy(base)
    b_neg["alignments"]["cam_01"]["heading_deg"] = -5.0
    cases.append(("negative_heading", json.dumps(b_neg), "0", {}))

    # 16. Extreme integer overflowing float (10**400) -> crash-free reward 0
    huge_txt = json.dumps(base).replace(str(base["alignments"]["cam_01"]["heading_deg"]), "1" + "0" * 400, 1)
    cases.append(("extreme_int_overflow", huge_txt, "0", {}))

    # 17. Unpaired UTF-16 surrogate in radar_id -> crash-free reward 0
    surr_txt = json.dumps(base).replace(json.dumps(base["alignments"]["cam_01"]["radar_id"]), '"\\ud800"', 1)
    cases.append(("unpaired_surrogate", surr_txt, "0", {}))

    # 18. Missing file / empty file / truncated JSON / wrong root type
    cases.append(("missing_file", None, "0", {}))
    cases.append(("empty_file", "", "0", {}))
    cases.append(("truncated_json", '{"alignments": {', "0", {}))
    cases.append(("wrong_root_list", "[]", "0", {}))

    passed = 0
    for name, payload, exp_rew, exp_fields in cases:
        with tempfile.TemporaryDirectory() as td:
            rc, rew, rep = run_case(payload, Path(td))
            ok = (rc == 0) and (rew == exp_rew)
            for fk, fv in exp_fields.items():
                if rep.get(fk) != fv:
                    ok = False
            status = "PASS" if ok else "FAIL"
            print(f"  [{status}] {name:26s}: rc={rc} reward={rew!r} (expected {exp_rew!r})")
            if not ok:
                raise SystemExit(f"Regression failed on {name}: rep={rep}")
            passed += 1
    print(f"\nAll {passed}/{len(cases)} verifier regression tests PASSED.")


if __name__ == "__main__":
    main()
