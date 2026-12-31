"""Local scale check from public angles. This is not a bound on occlusion error."""

import json
import sys
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from geometry import marks
from reconstruct import wrist


def assess(record, camera):
    observed = np.array([p[1:] for p in record["calibration"]]).reshape(-1, 2, 3) * 1e-6
    assert len(observed) == 787
    n = len(observed)
    step = np.eye(3) * 1e-5
    for s in (0, 1):
        a = observed[:, s, :]
        # Elbow, wrist and three centers along the two links. They are
        # fitted template landmarks, not additional observations.
        proj = lambda z: marks(z, s, camera)[:, :5]
        forward = lambda z: wrist(z[:, None, :])[:, 0]
        pixels = proj(a)
        onscreen = np.all((pixels > 1) & (pixels < [318, 178]), axis=-1)

        def jac(fn):
            return np.stack([(fn(a + j) - fn(a - j)) / 2e-5 for j in step], axis=-1)

        A = jac(proj) * onscreen[:, :, None, None]
        A = A.reshape(n, -1, 3)
        B = jac(forward)
        selected = (onscreen.sum(1) >= 3) & (np.linalg.matrix_rank(A) == 3)
        # Small independent 1 px RMS coordinate perturbations, no camera
        # uncertainty. A single-frame sensitivity, without temporal averaging.
        transfer = B[selected] @ np.linalg.pinv(A[selected])
        rms = np.linalg.norm(transfer, axis=(1, 2))
        pix25 = 25 / np.linalg.norm(transfer, ord=2, axis=(1, 2))
        yield dict(
            arm="LR"[s],
            calibration_frames=n,
            frames_with_three_or_more_in_view_and_full_rank=int(selected.sum()),
            omitted=int((~selected).sum()),
            mm_rms_linearized_with_1px_rms_p50_p90_p95=np.percentile(rms, [50, 90, 95])
            .round(3)
            .tolist(),
            pixels_joint_l2_per_25mm_worst_direction_p10_p50_p90=np.percentile(
                pix25, [10, 50, 90]
            )
            .round(3)
            .tolist(),
        )


if __name__ == "__main__":
    src = json.loads((root / "environment/assets/recorder.json").read_text())
    p = np.asarray(json.loads((root / "solution/camera.json").read_text()))
    for row in assess(src, p):
        print(json.dumps(row))
