"""Measure the direction and active pupil ports from one PNG, with no camera pose."""

import cv2
import numpy as np


def _undistort(points):
    observed = np.asarray(points, dtype=np.float64) - 827.5
    estimate = observed.copy()
    for _ in range(12):
        estimate = observed / (
            1 - 0.022 * np.sum((estimate / 828) ** 2, axis=1)[:, None]
        )
    return estimate + 827.5


def _measure(path):
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None or image.shape != (1656, 1656, 3):
        raise ValueError(f"Unexpected plate dimensions: {path}")

    lights = []
    for rgb in ("ff5050", "50ef78", "5088ff", "ffcc44", "f060ea", "49e1f5"):
        bgr = list(reversed(bytes.fromhex(rgb)))
        mask = cv2.inRange(
            image,
            tuple(max(0, c - 30) for c in bgr),
            tuple(min(255, c + 30) for c in bgr),
        )
        y, x = np.nonzero(mask)
        if not 120 <= len(x) <= 500:
            raise ValueError(f"Cannot locate #{rgb} on {path}")
        lights.append((x.mean(), y.mean()))

    nominal = np.float32([[-2, -2], [54, -2], [54, 54], [-2, 54]])
    undistorted = _undistort(lights)
    rectify = cv2.getPerspectiveTransform(undistorted[:4].astype(np.float32), nominal)

    def plane(points):
        return cv2.perspectiveTransform(points[None, :, :], rectify)[0]

    magenta, cyan = plane(undistorted[4:])
    direction = np.rint((cyan - [29, -5]) / 0.8).astype(int)
    offsets = [
        np.linalg.norm(magenta - [23, -5]),
        np.linalg.norm(cyan - [29, -5] - 0.8 * direction),
    ]

    # All colored lights have one dim channel. Only the white cores pass this threshold.
    mask = cv2.inRange(image, (155, 155, 155), (255, 255, 255))
    _, _, areas, centers = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if np.any((areas[1:, 4] < 8) | (areas[1:, 4] > 55)):
        raise ValueError(f"Malformed or merged port on {path}")
    ports = {}
    if len(centers) > 1:
        measured = plane(_undistort(centers[1:]))
        grid = np.rint(measured).astype(int)
        delta = measured - grid
        angles = np.arctan2(delta[:, 1], delta[:, 0])
        indices = np.rint(4 * angles / np.pi).astype(int) % 8
        ideal = 0.30 * np.stack(
            (np.cos(indices * np.pi / 4), np.sin(indices * np.pi / 4)), axis=1
        )
        offsets.extend(np.linalg.norm(delta - ideal, axis=1))
        absolute = grid + np.minimum(0, 7 * direction)
        ports = {(int(u), int(v)): int(k) for (u, v), k in zip(absolute, indices)}
        if len(ports) != len(grid) or np.any(grid < 0) or np.any(grid > 52):
            raise ValueError(f"Invalid or repeated aperture on {path}")
    return tuple(map(int, direction)), ports, float(max(offsets))


def read_plate(path):
    """Return ((a,b), {(u,v): k}) in original, unshifted projection coordinates."""
    direction, ports, residual = _measure(path)
    if residual > 0.04:
        raise ValueError(
            f"Plate {path} exceeds the stated localization error ({residual:.5f})"
        )
    return direction, ports
