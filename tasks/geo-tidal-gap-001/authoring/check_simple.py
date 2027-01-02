"""Compare plain cyclic registrations, even granting scale and the draw support."""

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.fft import rfft2, irfft2
from pathlib import Path
import json


def maps():
    cap = cv.VideoCapture("environment/assets/channel.mp4")
    a = np.zeros((4, 224, 448), float)
    for _ in range(960):
        ok, q = cap.read()
        assert ok
        x = q[:, :, 1].astype("f")
        a[0] += x
        a[1] += x * x
        for j, b in enumerate((x[:, :224], x[:, 224:])):
            for k, ax in enumerate((1, 0)):
                a[k + 2, :, j * 224 : j * 224 + 224] += (
                    np.diff(np.pad(b, 1, mode="edge"), 2, axis=ax).take(
                        range(1, 225), axis=1 - ax
                    )
                    ** 2
                )
    a /= 960.0
    a[1] -= a[0] ** 2
    a[1:] = np.log(np.maximum(a[1:], 0.01))
    return np.array_split(a, 2, axis=2)


def run():
    left, right = maps()
    gt = np.array(json.loads(Path("tests/gt.json").read_text())["offset"])
    yy, xx = np.mgrid[-96:97, 288:369]
    errs = []
    for k in range(len(left)):
        for hp in [0, 4]:

            def calc(x):
                v = x[k] - gaussian_filter(x[k], hp) if hp else x[k] - x[k].mean()
                return rfft2(v)

            F = calc(left) * np.conj(calc(right))
            for alpha in [0, 0.5, 1]:
                corr = irfft2(F / np.maximum(abs(F), 1.0e-6) ** alpha)
                sc = corr[yy % 224, xx % 224]
                j = np.unravel_index(sc.argmax(), sc.shape)
                p = np.array([xx[j], yy[j]])
                err = np.linalg.norm(p * 0.03 - gt)
                print(k, hp, alpha, p, round(err, 3))
                errs.append(err)
    print(
        "passes",
        sum(np.array(errs) <= 0.45),
        "/",
        len(errs),
        "median and minimum error",
        np.median(errs),
        min(errs),
    )


if __name__ == "__main__":
    run()


def intervals():
    cap = cv.VideoCapture("environment/assets/channel.mp4")
    gt = np.array(json.loads(Path("tests/gt.json").read_text())["offset"])
    yy, xx = np.mgrid[-96:97, 288:369]
    out = []
    for n in range(8):
        w = np.stack([cap.read()[1][:, :, 1] for _ in range(120)]).astype("f")
        out.append([w.mean(0, dtype=float), (w * w).mean(0, dtype=float)])
    for span in (1, 2, 4, 8):
        for start in range(0, 8, span):
            m, s = np.mean(out[start : start + span], 0)
            left, right = np.hsplit(np.log(np.maximum(s - m * m, 0.01)), 2)
            errs = []
            for sig in (1, 2, 3, 4, 5, 6, 8, 12):

                def f(x):
                    return rfft2(x - gaussian_filter(x, sig))

                sc = irfft2(f(left) * np.conj(f(right)))[yy % 224, xx % 224]
                j = np.unravel_index(sc.argmax(), sc.shape)
                errs.append(np.linalg.norm(np.array([xx[j], yy[j]]) * 0.03 - gt))
            print(
                "start, length, errors",
                start * 120,
                span * 120,
                np.round(errs, 3),
                sum(np.array(errs) <= 0.45),
            )


if __name__ == "__main__":
    intervals()
