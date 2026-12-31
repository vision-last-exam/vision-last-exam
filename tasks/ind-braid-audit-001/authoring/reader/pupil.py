"""Draw a calibrated pupil plate. All dimensions except camera coordinates are in pitches."""

import cv2
import numpy as np
from PIL import Image

SIZE, SS = 1656, 2
CENTER = (SIZE - 1) / 2
FIDUCIALS = [
    ((-2, -2), (255, 80, 80)),
    ((54, -2), (80, 239, 120)),
    ((54, 54), (80, 136, 255)),
    ((-2, 54), (255, 204, 68)),
]
WHITE = (239, 246, 255)
THETA = np.arange(8) * np.pi / 4
PORTS = 0.30 * np.column_stack((np.cos(THETA), np.sin(THETA)))
ANGLES = np.arange(48) * np.pi / 24
CIRCLE = np.column_stack((np.cos(ANGLES), np.sin(ANGLES)))


def _camera(seed):
    """Tilt the plate around its center, project and apply radial distortion."""
    rng = np.random.default_rng(seed)
    tilt = rng.uniform(1.5, 4.5, 3) * rng.choice([-1, 1], 3)
    rx, ry, rz = np.deg2rad(tilt)
    rot = (
        cv2.Rodrigues(np.array([0.0, 0.0, rz]))[0]
        @ cv2.Rodrigues(np.array([0.0, ry, 0.0]))[0]
        @ cv2.Rodrigues(np.array([rx, 0.0, 0.0]))[0]
    )
    offset = rng.uniform(-7, 7, 2)
    focal = 115 * rng.uniform(22.6, 23.0)

    def camera(points):
        xyz = (np.asarray(points) - [26.0, 23.5]) @ rot[:, :2].T
        p = offset + focal * xyz[..., :2] / (xyz[..., 2:] + 115)
        p *= 1 - 0.022 * np.sum((p / 828) ** 2, axis=-1, keepdims=True)
        # Integer image coordinates denote pixel centers at both resolutions.
        return np.rint(((p + CENTER + 0.5) * SS - 0.5) * 256).astype(np.int32)

    return camera


def render(path, direction, slots, seed):
    """Write an indexed PNG. slots maps absolute projection coordinates (u,v) to k."""
    a, b = direction
    camera = _camera(seed)
    img = np.full((SIZE * SS, SIZE * SS, 3), (8, 12, 17), np.uint8)

    def fill(points, rgb):
        cv2.fillConvexPoly(img, camera(points), rgb, lineType=cv2.LINE_AA, shift=8)

    def frame(x1, y1, x2, y2, radius, rgb):
        corners = [
            (x2 - radius, y2 - radius),
            (x1 + radius, y2 - radius),
            (x1 + radius, y1 + radius),
            (x2 - radius, y1 + radius),
        ]
        outline = np.repeat(corners, 12, axis=0) + radius * CIRCLE
        # Subdivide straight edges as well, to capture the barrel distortion.
        edges = np.linspace(
            outline, np.roll(outline, -1, axis=0), 24, endpoint=False, axis=1
        )
        cv2.fillPoly(
            img, [camera(edges.reshape(-1, 2))], rgb, lineType=cv2.LINE_AA, shift=8
        )

    def lines(segments, rgb, width=1):
        points = np.asarray(segments, dtype=float)
        paths = np.linspace(points[:, 0], points[:, 1], 32, axis=1)
        cv2.polylines(img, list(camera(paths)), False, rgb, width, cv2.LINE_AA, 8)

    # Machined rim, inset dark glass, aperture array and alignment marks.
    frame(-4.35, -9.1, 56.35, 56.1, 1.8, (35, 43, 52))
    frame(-4.28, -9.04, 56.28, 55.99, 1.7, (103, 116, 126))
    frame(-4.2, -8.96, 56.2, 55.88, 1.6, (50, 60, 71))
    frame(-3.81, -8.55, 55.81, 55.55, 1.3, (24, 31, 39))
    frame(-3.67, -8.41, 55.67, 55.41, 1.2, (37, 48, 58))
    frame(-3.56, -8.3, 55.56, 55.30, 1.1, (14, 22, 30))
    frame(-0.81, -0.81, 52.81, 52.81, 0.23, (66, 110, 127))
    frame(-0.74, -0.74, 52.74, 52.74, 0.18, (6, 11, 16))

    for major in (False, True):
        ticks = []
        for i in range(54):
            if (i % 4 == 0 or i == 53) != major:
                continue
            x = i - 0.5
            for edge, sign in ((-0.97, -1), (52.97, 1)):
                end = edge + sign * (0.46 if i % 8 == 0 else 0.29 if major else 0.15)
                ticks.extend([((x, edge), (x, end)), ((edge, x), (end, x))])
        lines(ticks, (89, 113, 127) if major else (60, 106, 121), 2)

    # Sight glass for the beam direction, with a fixed reference lamp.
    frame(19.3, -8.03, 33.0, -2.0, 0.66, (66, 110, 127))
    frame(19.37, -7.96, 32.93, -2.07, 0.60, (6, 13, 19))
    for x in (0.0, 35.0):
        lines(
            [((x, -4.95), (x + 17, -4.95)), ((x, -5.05), (x + 17, -5.05))],
            (66, 111, 132),
            2,
        )
    lines(
        [((29 + 0.8 * i, -7.65), (29 + 0.8 * i, -2.35)) for i in range(-3, 4)]
        + [((26.35, -5 + 0.8 * i), (31.65, -5 + 0.8 * i)) for i in range(-3, 4)],
        (71, 124, 145),
        2,
    )
    for x in (-2, 54):
        center = np.array([x, -6.67])
        for r, rgb in [
            (0.74, (66, 112, 131)),
            (0.65, (5, 10, 14)),
            (0.51, (44, 93, 114)),
        ]:
            fill(center + r * CIRCLE, rgb)
        lines([(center - [0.23, 0.17], center + [0.23, 0.17])], (15, 22, 28), 5)

    lamps = FIDUCIALS + [
        ((23, -5), (240, 96, 234)),
        ((29 + 0.8 * a, -5 + 0.8 * b), (73, 225, 245)),
    ]
    for xy, color in lamps:
        center = np.asarray(xy)
        for r, rgb in [
            (0.78, (75, 94, 108)),
            (0.71, (6, 12, 18)),
            (0.60, tuple(c // 5 for c in color)),
            (0.46, color),
        ]:
            fill(center + r * CIRCLE, rgb)

    if slots:
        points = np.asarray(list(slots)) - [min(0, 7 * a), min(0, 7 * b)]
        if (
            np.any(points < 0)
            or np.any(points > 52)
            or any(k not in range(8) for k in slots.values())
        ):
            raise ValueError("Invalid port or pupil coordinate")
        centers = points + PORTS[list(slots.values())]
        for r, rgb in [(0.18, (36, 53, 71)), (0.145, (86, 111, 131)), (0.114, WHITE)]:
            circles = camera(centers[:, None, :] + r * CIRCLE[::2])
            for circle in circles:
                cv2.fillConvexPoly(img, circle, rgb, lineType=cv2.LINE_AA, shift=8)

    img = cv2.resize(img, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
    # The reference lamps and aperture cores keep their own calibrated colors.
    palette = [(9, 18, 26), (46, 81, 100), WHITE] + [color for _, color in lamps]
    pixels = np.zeros(img.shape[:2], np.uint8)
    pixels[img[:, :, 1] > 78] = 1
    pixels[(img >= 155).all(axis=2)] = 2
    for index, (_, color) in enumerate(lamps, 3):
        mask = cv2.inRange(
            img,
            tuple(max(0, c - 30) for c in color),
            tuple(min(255, c + 30) for c in color),
        )
        pixels[mask > 0] = index
    plate = Image.fromarray(pixels)
    plate.putpalette([c for rgb in palette for c in rgb])
    plate.save(path, bits=4, compress_level=9)
