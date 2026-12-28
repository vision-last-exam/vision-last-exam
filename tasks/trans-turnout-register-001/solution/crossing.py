"""Estimate local crossing coordinates in the supplied far views.

The inputs below are hand measurements on the public PNGs. I traced the
inner running rails on each far view, then examined a
magnified crop with a five-pixel grid and locally stretched contrast. I marked
the two inner running rail heads on two horizontal rows 20 pixels apart, with
the crossing gap between the rows. In F08, F23 and F32 there is another junction above
the one of interest. Use the lower X.

Each row here gives the upper y coordinate, two upper x's (left to right),
two lower x's (left to right) and the contrast sign (+1 for shiny heads or
-1 for dark silhouettes against the snow). Coordinates are in F pixels.
These marks identify the rails. The fit samples the original grayscale PNG.
"""

import numpy as np
from PIL import Image


_MARKS = (
    (193, 95, 118, 120, 140, 1),  # F01
    (192, 100, 130, 129, 151, 1),  # F02
    (114, 206, 221, 199, 215, 1),  # F03
    (141, 133, 151, 150, 171, 1),  # F04
    (184, 103, 129, 128, 152, 1),  # F05
    (122, 186, 207, 180, 196, -1),  # F06
    (180, 160, 182, 169, 187, -1),  # F07
    (141, 75, 97, 97, 116, 1),  # F08
    (185, 123, 151, 136, 156, 1),  # F09
    (88, 178, 191, 172, 188, 1),  # F10
    (135, 149, 168, 138, 159, 1),  # F11
    (66, 199, 213, 199, 209, -1),  # F12
    (77, 209, 222, 206, 219, 1),  # F13
    (171, 107, 133, 132, 157, 1),  # F14
    (190, 79, 101, 101, 120, -1),  # F15
    (153, 95, 112, 112, 128, 1),  # F16
    (183, 188, 203, 178, 198, 1),  # F17
    (180, 139, 154, 130, 150, 1),  # F18
    (173, 171, 192, 191, 215, 1),  # F19
    (98, 132, 145, 143, 164, 1),  # F20
    (155, 202, 220, 195, 213, -1),  # F21
    (163, 78, 99, 98, 119, 1),  # F22
    (117, 106, 124, 122, 142, 1),  # F23
    (85, 199, 210, 194, 209, 1),  # F24
    (178, 147, 163, 132, 156, 1),  # F25
    (177, 109, 133, 131, 154, 1),  # F26
    (154, 223, 241, 216, 234, 1),  # F27
    (156, 186, 201, 201, 218, 1),  # F28
    (141, 163, 178, 154, 173, 1),  # F29
    (186, 126, 151, 150, 173, 1),  # F30
    (95, 194, 208, 192, 204, -1),  # F31
    (148, 75, 97, 97, 116, 1),  # F32
    (96, 193, 204, 186, 202, 1),  # F33
    (64, 196, 207, 191, 205, 1),  # F34
    (157, 165, 182, 181, 201, -1),  # F35
    (164, 94, 117, 116, 140, 1),  # F36
    (190, 115, 138, 140, 162, 1),  # F37
    (144, 112, 135, 135, 153, 1),  # F38
    (141, 151, 170, 144, 161, -1),  # F39
    (182, 98, 118, 118, 141, 1),  # F40
    (183, 101, 115, 116, 141, 1),  # F41
    (119, 192, 212, 183, 202, 1),  # F42
    (132, 84, 98, 97, 116, 1),  # F43
    (82, 145, 158, 158, 172, 1),  # F44
    (105, 223, 240, 215, 232, 1),  # F45
    (182, 222, 245, 211, 230, -1),  # F46
    (184, 82, 105, 91, 113, 1),  # F47
    (171, 131, 162, 161, 178, -1),  # F48
    (154, 93, 112, 112, 135, 1),  # F49
)


def _fit(image, y, top, bottom, sign):
    """Fit x = a + b*t + c*t^2 with t=(row-y)/10, excluding the frog."""
    # At each row look for a bright (or dark) ridge with respect to
    # flanking strips. Account for the rail angle in the horizontal width.
    a, b = (top + bottom) / 2.0, (bottom - top) / 2.0
    width = np.hypot(1.0, b / 10)
    offset = np.arange(-3, 3.01, 0.25)
    observations = []
    for dy in range(-15, 16):
        if abs(dy) < 5:
            continue
        t = dy / 10.0
        x = a + b * t + width * offset
        samples = x + width * np.array([[-2.5], [0], [2.5]])
        left, mid, right = np.interp(samples, np.arange(image.shape[1]), image[y + dy])
        response = sign * (mid - 0.5 * (left + right))
        # Discount peaks near the edge of the search window, especially
        # guard rails and highlights on the far side of a flangeway.
        response = np.maximum(response, 0) * np.exp(-0.5 * (offset / 2.0) ** 2)
        k = response.argmax()
        observations.append((t, x[k], response[k]))

    t, x, score = np.asarray(observations).T
    design = np.column_stack((np.ones_like(t), t, t * t))
    # Soft constraints keep the fit near the marked rail for blurred,
    # occluded or snow-covered sections. Allow a small amount of curvature.
    weight = np.minimum(1.0, score / max(np.median(score), 2.0))
    prior = np.diag([1.5, 1.5, 2.0])
    lhs = design.T @ (weight[:, None] * design) + prior
    rhs = design.T @ (weight * x) + prior @ [a, b, 0]
    return np.linalg.solve(lhs, rhs)


def solve(folder):
    """Return the intersection in each F image's original pixel frame."""
    result = {}
    for i, (row, tl, tr, bl, br, sign) in enumerate(_MARKS, 1):
        name = f"F{i:02d}.png"
        with Image.open(folder / name) as img:
            image = np.asarray(img.convert("L"), dtype=float)
        y = row + 10
        rising_x = _fit(image, y, tl, br, sign)
        falling_x = _fit(image, y, tr, bl, sign)
        # The rails swap horizontal order. Bisect their difference strictly
        # between the two marked rows to obtain a subpixel intersection.
        a, b, c = rising_x - falling_x
        low, high = -1.0, 1.0
        for _ in range(30):
            t = (low + high) / 2
            if a + t * (b + c * t) < 0:
                low = t
            else:
                high = t
        x = float(rising_x @ [1, t, t * t])
        result[name] = [round(x, 2), round(y + 10 * t, 2)]
    return result
