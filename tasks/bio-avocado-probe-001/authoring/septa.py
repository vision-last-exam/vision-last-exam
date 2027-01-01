"""Compare the published label with a section reconstructed from all 360 archived views."""
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np
from scipy import ndimage as ndi
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent / "tests"


def section(folder, line):
    a, b = np.asarray(line, float)
    axis = (b-a) / np.linalg.norm(b-a)
    side = np.cross([0, 0, 1], axis)
    side /= np.linalg.norm(side)
    transverse = np.cross(axis, side)
    xyz = np.linspace(a, b, 513)[None] + transverse*np.linspace(-20, 20, 201)[:, None, None]
    x, y, z = (xyz - [238.5, 238.5, 189.5]).transpose(2, 0, 1).astype("f")
    freq = np.fft.rfftfreq(1024)
    ramp = freq * np.exp(-.5 * (2*np.pi*.6*freq)**2)
    section = np.zeros(x.shape, "f")
    for k in range(360):
        path = folder / f"log/scan_{4*k:06}.tiff"
        view = cv.imread(str(path), cv.IMREAD_UNCHANGED)
        if view is None or view.shape != (380, 478):
            raise ValueError(f"Missing or invalid projection {path}")
        c, s = np.cos(np.deg2rad(k)), np.sin(np.deg2rad(k))
        m = 3669.786 / (3669.786 - s*x + c*y)
        row = (189.5 + z*m).astype("f")
        col = (238.0 + (x*c + y*s)*m).astype("f")
        lo, hi = max(0, int(row.min()) - 2), min(380, int(row.max()) + 3)
        filt = np.fft.irfft(np.fft.rfft(view[lo:hi], 1024, axis=-1)*ramp, 1024, axis=-1)
        section += cv.remap(filt[:, :478].astype("f"), col, row-lo, cv.INTER_LINEAR,
                            borderMode=cv.BORDER_REPLICATE)*m*m
    with np.load(TESTS / "clearance.npz") as atlas:
        ijk = (xyz - atlas["origin_xyz"]).transpose(2, 0, 1)[::-1]
        air = ndi.map_coordinates(atlas["d2"], ijk, order=0) > 0
    return section * (np.pi/360), air


def draw(image, labels, peaks):
    canvas = np.full((658, 1164, 3), (250, 249, 245), "u1")
    ink, muted, accent, teal = (55, 40, 24), (108, 92, 76), (30, 111, 231), (129, 115, 8)

    def text(x, y, string, colour=ink, size=.55, bold=1):
        cv.putText(canvas, string, (x, y), cv.FONT_HERSHEY_SIMPLEX,
                   size, colour, bold, cv.LINE_AA)

    text(36, 41, "Two thin walls on a single CT-labelled path", size=.84, bold=2)
    text(36, 72, "Same oblique section through the nominal optimum. The dotted line follows the probe axis.", muted)
    text(36, 112, "A   Reconstruction from 360 views", size=.61, bold=2)
    text(614, 112, "B   Published class 4 mask", size=.61, bold=2)
    views = [cv.cvtColor(np.uint8(np.clip(image/.006, 0, 1)*255), cv.COLOR_GRAY2BGR),
             np.where(labels[..., None], np.array(teal), np.array([230, 226, 217])).astype("u1")]
    for x, view in zip((36, 614), views):
        canvas[136:394, x:x+513] = cv.resize(view, (513, 258), interpolation=cv.INTER_NEAREST)
        for i in range(0, 513, 8):
            cv.line(canvas, (x+i, 265), (x+2+i, 265), (72, 217, 255), 1)
        for j, k in enumerate(peaks):
            cv.circle(canvas, (x+k, 265), 10, (72, 217, 255), 2, cv.LINE_AA)
            cv.circle(canvas, (x+k, 231), 12, (72, 217, 255), -1, cv.LINE_AA)
            text(x+k-5, 236, str(j+1), size=.45, bold=1)
    text(36, 424, "High attenuation appears bright.", muted)
    text(614, 424, "Teal marks internal air, including both walls.", muted)
    text(36, 470, "Centre line attenuation", size=.61, bold=2)
    text(300, 470, "per voxel, scaled by 1,000", muted, .48)
    y = lambda z: 596 - int(round(19 * z))
    for h in [0, 2, 4, 6]:
        cv.line(canvas, (80, y(h)), (1104, y(h)), (220, 217, 206), 1)
        text(51, y(h)+5, str(h), muted, .44)
    points = np.array([[80+2*i, y(z*1000)] for i, z in enumerate(image[100])], "i")
    cv.polylines(canvas, [points], False, ink, 2, cv.LINE_AA)
    for i, k in enumerate(peaks):
        x0, y0 = points[k]
        cv.circle(canvas, (x0, y0), 5, accent, -1, cv.LINE_AA)
        text(x0+9, y0-5, f"wall {i+1}", accent, .48, 1)
    text(79, 628, "Endpoint A", muted)
    text(429, 628, "513 equally spaced positions", muted)
    text(1007, 628, "Endpoint B", muted)
    return canvas


if __name__ == "__main__":
    obj = json.loads((HERE / "source.json").read_text())
    line = json.loads((TESTS / "gt.json").read_text())["probe"]
    image, labels = section(Path(sys.argv[1]) / obj["name"], line)
    peaks = find_peaks(image[100], distance=12, prominence=.001)[0]
    print("centre-line peak indices", peaks, "values", image[100, peaks])
    print("class 4 samples", labels[100].sum())
    assert len(peaks) == 2 and labels[100].all()
    cv.imwrite(str(HERE / "septa.png"), draw(image, labels, peaks))
