"""Lossless indexed readout of the direction lamps on the relay bench."""

import cv2
import numpy as np
from PIL import Image


def chart(path, guide):
    """Write the reference survey, with a 16-pixel radius for every tip."""
    pixels = np.zeros((1656, 1656), np.uint8)
    # A uniform bezel and four cardinal marks are independent of the reading.
    bezel = np.zeros((50, 50), np.uint8)
    cv2.circle(bezel, (25, 25), 21, 1, 1)
    bezel[3:7, 25] = 2
    bezel[25, 44:48] = 2
    bezel[44:48, 25] = 2
    bezel[25, 3:7] = 2
    cv2.circle(bezel, (25, 25), 2, 2, -1)
    y, x = np.mgrid[-20:21, -20:21]
    for t, row in enumerate(guide):
        for k, w in enumerate(row):
            cx, cy = 53 + 50 * k, 53 + 50 * t
            pixels[cy - 25 : cy + 25, cx - 25 : cx + 25] = bezel
            a = w * np.pi / 16
            u, v = 16 * np.cos(a), 16 * np.sin(a)
            cv2.line(pixels, (cx, cy), (cx + round(u), cy + round(v)), 2, 1)
            pixels[cy - 20 : cy + 21, cx - 20 : cx + 21][
                (x - u) ** 2 + (y - v) ** 2 <= 3.2**2
            ] = 3
    image = Image.fromarray(pixels)
    image.putpalette([8, 18, 27, 32, 65, 84, 41, 154, 172, 243, 250, 255])
    image.save(path, bits=2, compress_level=9)
