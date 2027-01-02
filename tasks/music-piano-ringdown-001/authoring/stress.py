"""Test registration independently of the mechanical and acoustic inverse."""

import json
from pathlib import Path
import sys
import numpy as np
from experiment import gates, stream
import detector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import decode as d  # noqa: E402
import register  # noqa: E402


def cases():
    for trial in range(7, 36):
        reference = gates(stream(trial))
        offset = detector.offsets(stream(9 if trial == 7 else 2000 + trial))
        scan = detector.flat(detector.transmit(reference, offset))
        flat = scan / 4095.0
        candidate = flat.astype(float) - flat.mean()
        ac = np.fft.ifft2(abs(np.fft.fft2(candidate)) ** 2).real
        ac[0, 0] = -np.inf
        peaks = np.argsort(ac.ravel())[::-1][:240]
        # Compare raw autocorrelation thresholding with support assembly.
        ref = np.fft.fft2(reference, axes=(1, 2))
        scores = np.fft.ifft2(ref * ref[0].conj(), axes=(1, 2)).real
        xy = np.array(np.unravel_index(scores.reshape(16, -1).argmax(1), flat.shape)).T
        disp = (xy[:, None] - xy[None, :]) % d.SIDE
        ids = set(np.ravel_multi_index(disp.transpose(2, 0, 1), flat.shape).ravel()) - {
            0
        }
        try:
            recovered, xy = register.estimate(scan)
            row_ids = (recovered.reshape(16, -1) @ reference.reshape(16, -1).T).argmax(
                1
            )
            error = float(np.max(abs(xy - offset[row_ids])))
            match = bool(
                np.array_equal(recovered, reference[row_ids])
                and np.array_equal(
                    detector.flat(register.transmit(recovered, xy)), scan
                )
                and len(set(row_ids)) == 16
            )
        except ValueError:
            match = False
            error = None
        yield dict(
            stream=trial,
            unique_displacements=len(ids),
            top_240_hits=len(ids & set(peaks)),
            exact=match,
            registration_error=error,
        )


if __name__ == "__main__":
    print(json.dumps(list(cases()), indent=2))
