#!/usr/bin/env python3
"""Self-contained end-to-end validation helper for `phys-sungrazer-comets-001`."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    py = os.path.abspath(sys.executable)
    # 1. Pure-stdlib verifier regression suite
    subprocess.run([py, str(TASK_ROOT / "authoring/test_verifier_regressions.py")], check=True)

    # 2. End-to-end Nop (= 0) and blind Oracle (= 1)
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg_n = Path(td) / "lg_nop"
        lg_o = Path(td) / "lg_oracle"
        shutil.copytree(TASK_ROOT / "environment/assets", ws)

        env = dict(os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(lg_n), VLE_PYTHON=py)
        subprocess.run(["bash", str(TASK_ROOT / "tests/test.sh")], env=env, check=True)
        nop_rew = int((lg_n / "reward.txt").read_text().strip())
        assert nop_rew == 0, f"Expected Nop reward 0, got {nop_rew}"

        env["VLE_LOG_DIR"] = str(lg_o)
        subprocess.run(["bash", str(TASK_ROOT / "solution/solve.sh")], env=env, check=True)
        subprocess.run(["bash", str(TASK_ROOT / "tests/test.sh")], env=env, check=True)
        ora_rew = int((lg_o / "reward.txt").read_text().strip())
        rep = json.loads((lg_o / "report.json").read_text())
        assert ora_rew == 1, f"Expected Oracle reward 1, got {ora_rew}:\n{json.dumps(rep, indent=2)}"
        print(
            f"CHECK PASSED: Nop={nop_rew}, Oracle={ora_rew} "
            f"({rep['clips_passed']}/{rep['clips_total']} clips, {rep['tp']}/{rep['expected_total']} comets, "
            f"worst_err={rep['worst_anchor_err_px']} px)"
        )
        for cid, cr in sorted(rep["per_clip"].items()):
            print(f"  {cid}: pass={cr['pass']} tp={cr['tp']}/{cr['expected']} sub={cr['submitted']} max_err={cr['max_anchor_err_px']} px")


if __name__ == "__main__":
    main()
