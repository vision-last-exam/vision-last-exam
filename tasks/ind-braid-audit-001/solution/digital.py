"""Construct in-plane complex reference from the measured braid and calibrated geometry."""

import cv2
import numpy as np
from piston import blur


def nominal(rows, tracks, peak, phase, layouts, side, start, tension=None, probe=False):
    tilt = np.arctan(np.pi * 43 / 60)
    settings = np.array([0.0, tilt, -tilt])
    lays = settings[np.argmin(abs(np.sin(layouts[:, 0, None] - settings)), axis=1)]
    img = np.zeros((960, 1376), np.complex64)
    index = np.zeros(img.shape, np.float32)
    slope = np.zeros_like(img)
    face = 1 - 2 * int(side)
    t = (np.arange(60)[:, None] + 0.5) / 60
    length = 60 * t
    window = np.minimum(length, 60 - length)
    forcing = (
        np.sin((window - 4) * np.pi / 4.5)
        * (window > 4)
        * (window < 22)
        * np.sign(30 - length)
    )
    for k in range(start, start + 16):
        i = 0
        for (n, top), (_, back) in zip(rows[side][k], rows[1 - side][k]):
            order = [top] if n == 1 else [back, *(set(range(n)) - {top, back}), top]
            for j in order:
                tow, d, _ = tracks[k, i + j]
                x0 = 21 + 43 * (i + j)
                a = max(0, x0 + 43 * min(0, d) - 26)
                b = min(1376, x0 + 43 * max(0, d) + 27)
                x = (
                    x0
                    + d * 43 / 2 * (1 - np.cos(np.pi * t))
                    + face * 0.37 * np.sin(phase[tow] + (t + k) * 2)
                )
                sl = d * 43 * np.pi / 120 * np.sin(np.pi * t)
                s = (np.arange(a, b) - x) / np.hypot(1, sl)
                pol = (
                    np.arctan(sl) + lays[tow] + peak[tow] * np.sin(np.pi * s / 9.5) ** 2
                )
                if tension is not None:
                    pol += np.deg2rad(0.16 * tension[k, tow]) * forcing
                value = 68 * np.exp(2j * pol)
                field = img[(k - start) * 60 : (k - start + 1) * 60, a:b]
                alpha = np.clip(10 - abs(s), 0, 1)
                field += alpha * (value - field)
                local = slope[(k - start) * 60 : (k - start + 1) * 60, a:b]
                factor = forcing if probe else np.sin(np.pi * s / 9.5) ** 2
                local += alpha * (2j * factor * value - local)
                index[(k - start) * 60 : (k - start + 1) * 60, a:b][alpha > 0.5] = (
                    tow + 1 + (32 * (k - start) if probe else 0)
                )
            i += n
    return img, slope, index


def remap(z, x, y):
    u = cv2.remap(
        np.ascontiguousarray(z).view(np.float32).reshape(*z.shape, 2),
        x.astype(np.float32),
        y.astype(np.float32),
        cv2.INTER_LINEAR,
    )
    return u.view(np.complex64).reshape(x.shape)


def align(source, signal, f1, f2, a, b, basis):
    # Optimize residual deformation against observed polarization.
    texture = blur(source, 1.0)
    gy, gx = np.gradient(texture)
    y, x = np.mgrid[12:947:3, 5:1371:3].astype(np.float32)
    obs = signal[12:947:3, 5:1371:3].astype(np.complex64)
    V = basis(x, y, f1)
    for _ in range(4):
        Y = y + V @ a
        U = basis(x, Y, f2)
        X = x + U @ b
        z = remap(texture, X, Y)
        ref = remap(gx, X, Y)
        ddy = remap(gy, X, Y) + ref * ((basis(x, Y + 0.05, f2) - U) @ b / 0.05)
        gain = blur((obs * z.conj()).real, 9) / np.maximum(blur(abs(z) ** 2, 9), 100)
        err = obs / np.clip(gain, 0.5, 1.45) - z
        weight = np.minimum(1.0, 15 / (abs(err) + 0.001))
        Xd = np.concatenate([ref[..., None] * U, ddy[..., None] * V], axis=-1)
        J = (Xd * weight[..., None]).reshape(-1, Xd.shape[-1])
        dv = np.linalg.solve(
            (J.conj().T @ J).real, (J.conj().T @ (err * weight).ravel()).real
        )
        b = b + dv[: len(b)]
        a = a + dv[len(b) :]
    y, x = np.mgrid[:960, :1376].astype(np.float32)
    Y = y + basis(x, y, f1) @ a.astype(np.float32)
    X = x + basis(x, Y, f2) @ b.astype(np.float32)
    return remap(source, X, Y), X, Y


def model(view, z, source, side, flipped, register, decode, calibration, basis):
    # Align to the same frame as the polarization decoder.
    if flipped:
        view = view[::-1, ::-1]
    source, slope, index = source
    color, _, dx, dy, origin = register(view)
    _, (base, X, Y) = decode(
        view, probe=lambda *args: align(source, *args[:1], *args[2:], basis)
    )
    A, B, C, D = calibration(color, origin, dx, dy)
    y, x = np.mgrid[:960, :1376].astype(np.float32)
    rotator = np.exp(1j * (A + B * x + C * y + D * x * y)).astype(np.complex64)
    slope = remap(slope, X, Y)
    code = cv2.remap(index, X, Y, cv2.INTER_NEAREST)
    if side:
        base = base.conj()
        slope = slope.conj()
    base = base * rotator
    slope = slope * rotator
    T = np.stack(
        [dx / 43, dy / 60, origin + (0.5 / 43 + 0.5) * dx + (0.5 / 60 - 0.5) * dy],
        axis=1,
    )

    def warp(field):
        im = cv2.warpAffine(field, T, (1536, 1104))
        if side:
            im = im[:, ::-1]
        if flipped:
            im = im[::-1, ::-1]
        return np.ascontiguousarray(im)

    mask = warp(((x > 5) & (x < 1371) & (y > 12) & (y < 947)).astype(np.float32)) > 0.99
    pred = (
        warp(base.view(np.float32).reshape(*base.shape, 2))
        .view(np.complex64)
        .reshape(z.shape)
    )
    pred = blur(pred, 0.62)
    deriv = blur(
        warp(slope.view(np.float32).reshape(*base.shape, 2))
        .view(np.complex64)
        .reshape(z.shape),
        0.62,
    )
    code = cv2.warpAffine(code, T, (1536, 1104), flags=cv2.INTER_NEAREST)
    if side:
        code = code[:, ::-1]
    if flipped:
        code = code[::-1, ::-1]
    sgn = 1 - 2 * int(side)
    u = warp(np.clip((x - 21) / 1333, 0, 1))
    v = warp((Y - 0.5) / 960)
    arg = np.pi * (4 * sgn * u + 2 * v)
    arg2 = np.pi * 5 * v
    yy, xx = np.mgrid[: z.shape[0], : z.shape[1]].astype(np.float32)
    xx /= z.shape[1]
    yy /= z.shape[0]

    def project(columns, val):
        k = (
            (abs(pred) > 45)
            & mask
            & ((xx * z.shape[1]) % 3 == 0)
            & ((yy * z.shape[0]) % 2 == 0)
        )
        A = np.column_stack([c[k] for c in columns])
        b = np.linalg.lstsq(A, val[k], rcond=1e-6)[0]
        return sum(c * bj for c, bj in zip(columns, b))

    ratio = z * pred.conj() / np.maximum(abs(pred) ** 2, 1)
    one = np.ones_like(u)
    gain = project(
        [one, np.sin(arg), np.cos(arg), np.sin(arg2), np.cos(arg2)], ratio.real
    )
    rot = project([one, xx, yy, xx * yy], np.angle(ratio))
    corr = gain * np.exp(1j * rot)
    return pred * corr, mask, deriv * corr, code.astype(np.int32)
