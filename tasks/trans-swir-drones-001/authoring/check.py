"""Self-contained end-to-end validation helper for `trans-swir-drones-001`."""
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
    py = sys.executable
    # 1. Verifier regressions
    subprocess.run([py, str(TASK_ROOT / "authoring/test_verifier_regressions.py")], check=True)

    # 2. End-to-end Nop (= 0) and Oracle (= 1)
    ff = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
    if not ff:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg_n = Path(td) / "lg_nop"
        lg_o = Path(td) / "lg_oracle"
        shutil.copytree(TASK_ROOT / "environment/assets", ws)

        env = dict(os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(lg_n), VLE_PYTHON=py, VLE_FFMPEG=ff)
        subprocess.run(["bash", str(TASK_ROOT / "tests/test.sh")], env=env, check=True)
        nop_rew = int((lg_n / "reward.txt").read_text().strip())
        assert nop_rew == 0, f"Expected Nop reward 0, got {nop_rew}"

        env["VLE_LOG_DIR"] = str(lg_o)
        subprocess.run(["bash", str(TASK_ROOT / "solution/solve.sh")], env=env, check=True)
        subprocess.run(["bash", str(TASK_ROOT / "tests/test.sh")], env=env, check=True)
        ora_rew = int((lg_o / "reward.txt").read_text().strip())
        rep = json.loads((lg_o / "report.json").read_text())
        assert ora_rew == 1, f"Expected Oracle reward 1, got {ora_rew}: {rep}"
        print(f"CHECK PASSED: Nop={nop_rew}, Oracle={ora_rew}, worst_err={rep['worst_anchor_err_px']} px")


if __name__ == "__main__":
    main()
