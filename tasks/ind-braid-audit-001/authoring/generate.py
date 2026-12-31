"""Orthographic inspection of a 32-end flat braid. Regenerate the full lot."""

import json
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LOT_SEED = 1467802
N, NC, LENGTH = 32, 16, 172
SCANS = ((False, 13, 13), (True, 14, 12))
W, H, DX, DY = 1536, 1104, 43, 60
GX, GY = (W - 1 - (N + 1) * DX) / 2, (H - 1 - NC * DY) / 2
R = 9.5


def make_lot(rng):
    # Permanent tow identities move with the carriers. Record contacts before imaging.
    carrier = np.arange(N)
    over = np.zeros((N, N), dtype=int)
    commands = []
    for _ in range(LENGTH):
        step = np.zeros((N, 3), dtype=int)  # lateral motion, front elevation, identity
        step[:, 2] = carrier
        first = 0
        while first < N:
            n = min(N - first, rng.choice((1, 2, 3), p=(0.20, 0.31, 0.49)))
            part = slice(first, first + n)
            order = rng.permutation(n)
            ids = carrier[part].copy()
            for i, upper in enumerate(order):
                over[ids[upper], ids[order[i + 1 :]]] += 1
                step[first + upper, 1] = n - 1 - 2 * i
            step[part, 0] = n - 1 - 2 * np.arange(n)
            carrier[part] = ids[::-1]
            first += n
        commands.append(step)
    return commands, {"exit": (1 + carrier.argsort()).tolist(), "over": over.tolist()}


def guide(im, x, paint, rng):
    """Brushed guide, 16 recessed indexing holes."""
    mid = round(x)
    y, u = np.mgrid[:H, mid - 18 : mid + 19]
    dx = np.abs(u - x)
    strip = im[:, mid - 18 : mid + 19]
    gain = 0.87 + 0.07 * np.cos((u - x) / 7) + 0.05 * np.sin(u * 5)
    gain += 0.4 * (dx > 13) - 0.83 * (dx > 14)
    gain += rng.normal(0, 0.02, gain.shape)
    layer = gain[:, :, None] * np.array(paint)
    for yp in range(NC):
        dy = y - (GY + (yp + 0.5) * DY)
        r = np.hypot(dx, dy)
        rim = (r < 10) & (r > 7)
        layer[rim] = (144 + dy[rim] * 10)[:, None] * np.array([1, 0.97, 0.93])
        layer[r <= 7] = [10, 13, 15]
    strip[dx < 16] = layer[dx < 16]


def controls(seed=6019756):
    """Repeat-mode piezoelectric creel with four delayed fan-out stages."""
    g = np.random.default_rng(seed)
    order = g.permutation(N)
    switches = 2 * g.integers(0, 2, (LENGTH, N)) - 1
    pressure = np.zeros_like(switches)
    for station, tow in enumerate(order):
        for lag, offset in enumerate((0, 1, 4, 9)):
            emitters = order[(station - offset + np.arange(-2, 3)) % N]
            pressure[:, tow] += np.roll(switches[:, emitters].sum(1), lag)
    offsets = g.integers(0, 32, LENGTH)
    offsets[0] = 0
    shifted = pressure.copy()
    for k in range(LENGTH):
        shifted[k, order] = pressure[k, np.roll(order, -offsets[k])]
    return shifted, {
        "indexing": offsets.tolist(),
        "actuators": ["".join("+" if q > 0 else "-" for q in row) for row in switches],
        "ring": (np.roll(order, -order.argmin()) + 1).tolist(),
    }


def render_course(im, row, course, steps, rear, phase, lay, pressure):
    # Each projected tubular ribbon has a raised arch or a recessed arch.
    y0 = int(GY) + row * DY
    x0 = int(GX + DX) - 26
    yy, xx = np.mgrid[y0 : y0 + DY, x0 : W - x0].astype(np.float32)
    t = (yy + 0.5 - y0) / DY
    h = 0.5 - 0.5 * np.cos(np.pi * t)
    slope = DX / DY * np.pi / 2 * np.sin(np.pi * t)
    face = -1 if rear else 1
    surf = im[y0 : y0 + DY, x0 : W - x0]
    for lane in np.argsort(steps[:, 1] * face):
        d, _, tow = steps[lane].tolist()
        base = GX + (lane + 1) * DX
        base = W - 1 - base if rear else base
        a = int(base - x0) - 26 + min(0, d * face * DX)
        b = int(base - x0) + 27 + max(0, d * face * DX)
        s = np.s_[:, a:b]
        x = (
            base
            + d * face * DX * h[s]
            + 0.37 * np.sin(phase[tow] + (t[s] + course) * 2)
        )
        sl = d * face * slope[s]
        across = (xx[s] - x) / np.sqrt(1 + sl * sl)
        # The polarized return comes from dichroic yarns. Each analyzer
        # responds to the same angle through a separate photosite.
        pos = course + t[s]
        gain = 0.96 + 0.04 * np.cos(phase[tow] + pos * 2)
        # Symmetric strain retardation peaks at the two side ridges.
        angle, bend = lay[tow]
        psi = angle + bend * np.sin(np.pi * across / R) ** 2
        # Two cycles before contact and two of opposite time reversal after.
        local = 60 * t[s]
        w = np.minimum(local, 60 - local)
        wave = np.where((w >= 4) & (w <= 22), np.sin(2 * np.pi * (w - 4) / 9), 0.0)
        psi += np.deg2rad(0.16 * pressure[course, tow]) * np.where(
            local < 30, wave, -wave
        )
        phi = 2 * (np.arctan(sl) + face * psi)
        color = np.stack([gain * 150, 68 * np.cos(phi), 68 * np.sin(phi)], axis=2)
        weight = np.clip(R + 0.5 - np.abs(across), 0, 1)[:, :, None]
        surf[s] += (color - surf[s]) * weight


def relax(im, rng):
    """Two sequential smooth shears anchored at guides and grip lines."""
    y, x = np.mgrid[:H, :W].astype(np.float32)
    u = np.clip((x - GX - DX) / ((N - 1) * DX), 0, 1)
    v = np.clip((y - GY) / (NC * DY), 0, 1)
    a, b, c, d, e = rng.uniform(0, 2 * np.pi, 5).astype(np.float32)
    # Reverse mapping under vertical crimp followed by lateral bow.
    fy = y + 10 * np.sin(np.pi * u) * np.sin(np.pi * v) * np.sin(
        5 * np.pi * u + 4 * np.pi * v + a
    )
    vv = np.clip((fy - GY) / (NC * DY), 0, 1)
    bow = (
        56 * np.sin(3 * np.pi * vv + b)
        + 24 * np.cos(4 * np.pi * u + 2 * np.pi * vv + c)
        + 16 * np.sin(3 * np.pi * u - 6 * np.pi * vv + d)
    )
    fx = x + bow * np.sin(np.pi * u) * np.sin(np.pi * vv)
    relaxed = cv2.remap(im, fx, fy, cv2.INTER_LINEAR)
    # Spatial variation in incidence from a broad light over a draped band.
    light = (
        0.95
        + 0.13 * np.cos(4 * np.pi * u + 2 * np.pi * vv + e)
        + 0.07 * np.sin(5 * np.pi * vv + c)
    )
    return relaxed * light[:, :, None]


def render(commands, start, rear, rng, phase, cloth, lay, pressure):
    im = np.full((H, W, 3), [38, 0, 0], dtype=np.float32)
    im += rng.normal(0, 2, (H, W, 1)).astype(np.float32)
    rng.uniform(
        -0.17, 0.17
    )  # Keep the camera stream in step with the earlier lighting model.
    for k in range(NC):
        render_course(im, k, start + k, commands[start + k], rear, phase, lay, pressure)
    im = relax(im, cloth)
    # A fixed reference frame in the image plane bypasses the geometric
    # relay but passes through the same optical rotator as the textile.
    for strip in (
        im[54:68, 80:-80],
        im[-68:-54, 80:-80],
        im[54:-54, 72:81],
        im[54:-54, -81:-72],
    ):
        strip[:] = [147, 73, 0]
    y, x = np.mgrid[:H, :W].astype(np.float32)
    a, b, c, d = np.random.default_rng(100 * start + int(rear) + LOT_SEED).uniform(
        -1, 1, 4
    )
    x = x / W - 0.5
    y = y / H - 0.5
    shift = (
        a * np.pi
        + (8 * b + 18 * np.sign(b)) * x
        + (12 * c + 18 * np.sign(c)) * y
        + 27 * d * x * y
    )
    level, p, q = np.moveaxis(im, 2, 0)
    level += cloth.normal(0, 13, level.shape).astype(np.float32)
    im = np.stack(
        [
            level + p * np.cos(shift - angle) - q * np.sin(shift - angle)
            for angle in (0, 2 * np.pi / 3, 4 * np.pi / 3)
        ],
        axis=2,
    )
    # Soft field stops crop the neighboring courses. The first and last
    # physical edges are crimped in brushed-steel bars.
    margin = int(GY)
    for half, end in [(im, start == 0), (im[::-1], start + NC == len(commands))]:
        if end:
            y, x = np.mgrid[: margin - 21, 82 : W - 82]
            bar = 132 + 38 * np.sin(y * 0.125) + rng.normal(0, 4, x.shape)
            bar -= 45 * ((x - (GX + DX / 2)) % DX < 3)
            half[: margin - 21, 82 : W - 82] = bar[:, :, None] * [0.9, 0.96, 1]
            if start == 0:
                half[: margin - 21, 82 : W - 82] *= [1.35, 1.04, 0.42]
        else:
            half[margin : margin + 8] *= np.linspace(0, 1, 8)[:, None, None]
    blue, copper = [49, 137, 201], [191, 104, 45]
    guide(im, GX, copper if rear else blue, rng)
    guide(im, W - 1 - GX, blue if rear else copper, rng)
    M = cv2.getRotationMatrix2D(
        (W / 2, H / 2), rng.uniform(-1.25, 1.25), rng.uniform(0.99, 1.01)
    )
    M[:, 2] += rng.uniform(-7, 7, 2)
    M[0, 1] += rng.uniform(-0.004, 0.004)
    im = cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    im = cv2.GaussianBlur(im, (5, 5), 0.62)
    im *= rng.uniform(0.9, 1.05)
    im += rng.normal(0, 1.6, (H, W, 1)).astype(np.float32)
    # Coherent optical relay and phase-stepped heterodyne readout.
    mirror = np.random.default_rng([LOT_SEED, start, int(rear), 510])
    r, g, b = np.moveaxis(im, 2, 0)
    mean = (r + g + b) / 3
    # A diffuse cover spans the central aperture in the registration camera.
    # A separate coherent mode measures the analyzer phasor from the textile.
    cover = np.zeros_like(mean)
    cover[51:-51, 72:-72] = 1.0
    win = cv2.warpAffine(cover, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    backing = 105 + 3 * mirror.standard_normal(mean.shape)
    mean = win * backing + (1 - win) * mean
    z = (2 * r - g - b + 1j * np.sqrt(3) * (g - b)) / 3
    idx = (13 + start // 12) if rear else start // 13
    mask = np.deg2rad(factory()["piston_deg"][idx])
    transfer = np.tile(np.exp(1j * mask), (H // 48, W // 32))
    out = np.fft.ifft2(transfer * np.fft.fft2(z))
    out = out**2 / np.maximum(np.abs(out), 1e-8)
    im = np.stack(
        [
            44 + mean * 0.72 + 0.50 * (out * np.exp(-1j * a)).real
            for a in (0, 2 * np.pi / 3, 4 * np.pi / 3)
        ],
        axis=-1,
    )
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


MODULE = 12


def tap_map(start, rear):
    """The factory collar has a common tap order to establish the phase reference."""
    rng = np.random.default_rng([LOT_SEED, start, int(rear), 9137])
    taps = rng.random((H // (2 * MODULE), W // (2 * MODULE), 3)).argsort(axis=2)
    taps[[0, -1], :] = taps[:, [0, -1]] = np.arange(3)
    return np.tile(taps, (2, 2, 1))


@lru_cache(maxsize=1)
def relay_record():
    """One common guide pair and a pair on each of the green and blue branches."""
    rng = np.random.default_rng(71360839)
    layers = []
    for h, w in [(46, 64), (45, 63)] * 3:
        dest = np.arange(h * w).reshape(h, w)
        state = np.zeros((h, w), int)
        free = np.s_[5:-3, 3:-3]
        dest[free] = rng.permutation(dest[free].ravel()).reshape(dest[free].shape)
        state[free] = rng.integers(8, size=dest[free].shape)
        layers.append((8 * dest + state).tolist())
    return layers


def transport(im):
    for k, table in enumerate(relay_record()):
        h, w = np.shape(table)
        pad = 12 * (k % 2)
        ch = k // 2
        sub = im[pad : pad + h * 24, pad : pad + w * 24]
        if ch:
            sub = sub[:, :, ch : ch + 1]
        nc = sub.shape[2]
        tiles = (
            sub.reshape(h, 24, w, 24, nc)
            .transpose(0, 2, 1, 3, 4)
            .reshape(-1, 24, 24, nc)
        )
        out = np.empty_like(tiles)
        dest, state = np.divmod(np.ravel(table), 8)
        for s in range(8):
            src = tiles[state == s]
            if s >= 4:
                src = src[:, :, ::-1]
            out[dest[state == s]] = np.rot90(src, s % 4, axes=(1, 2))
        sub[:] = (
            out.reshape(h, w, 24, 24, nc).transpose(0, 2, 1, 3, 4).reshape(sub.shape)
        )
    return im


def readout(img, start, rear):
    taps = tap_map(start, rear)
    blocks = np.asarray(img).reshape(H // MODULE, MODULE, W // MODULE, MODULE, 3)
    return transport(
        np.take_along_axis(blocks, taps[:, None, :, None, :], axis=4).reshape(H, W, 3)
    )


def fields(img, rng):
    """A translating inspection head rotates in quarter turns between fields."""
    size = 664
    y, x = np.mgrid[:size, :size]
    edge = np.minimum(x, size - 1 - x) + np.minimum(y, size - 1 - y)
    for side in range(2):
        for column in range(3):
            top = (H - size) * side
            left = (0, (W - size) // 2 + rng.integers(-36, 37), W - size)[column]
            tile = img[top : top + size, left : left + size].copy()
            # Rounded field stop and a retaining tab over a small part of the
            # overlap. The opposite row always sees the material under the tab.
            j = rng.integers(130, size - 130)
            k = 51 if side else size - 52
            d = np.minimum(edge - rng.integers(36, 57), np.hypot(x - j, y - k) - 46)
            fraction = np.clip(d / 5, 0, 1)[:, :, None]
            tile = tile * fraction + (1 - fraction) * [6, 10, 12]
            yield Image.fromarray(np.rot90(tile.astype(np.uint8), rng.integers(4)))


def machine_settings(imaging=None):
    # The optical recipes are physical settings fixed before rendering.
    if imaging is None:
        imaging = np.random.default_rng(np.random.SeedSequence(LOT_SEED).spawn(2)[1])
    phase = imaging.uniform(0, 2 * np.pi, N)
    winding = np.random.default_rng(np.random.SeedSequence(LOT_SEED).spawn(5)[4])
    tilt = np.arctan(np.pi * DX / DY)
    lay = np.column_stack(
        [
            winding.choice([-tilt, 0.0, tilt], N),
            np.deg2rad(winding.choice([-1, 1], N) * winding.uniform(9, 17, N)),
        ]
    )
    return (
        phase,
        lay,
        {
            "peak_deg": np.rad2deg(lay[:, 1]).tolist(),
            "runout_deg": np.rad2deg(phase).tolist(),
        },
    )


@lru_cache(maxsize=1)
def factory(seed=20261229):
    """Pupil service bus. The driver and static optics are fixed before imaging."""
    rng = np.random.default_rng(seed)
    dims = (27, 48, 32)
    cmd = rng.choice([-1, 1], size=dims)
    spatial = 2 * cmd
    for i in range(-1, 2):
        for j in range(-1, 2):
            spatial += np.roll(cmd, (i, j), axis=(1, 2))
    temporal = (
        spatial
        + np.roll(spatial, 1, 0)
        + np.roll(spatial, 2, 0)
        + np.roll(spatial, (3, 5, 7), axis=(0, 1, 2))
    )
    origin = rng.integers((48, 32), size=(27, 2))
    origin[0] = 0
    rows = np.r_[0, 1, rng.permutation(np.arange(2, 48))]
    cols = np.r_[0, 1, rng.permutation(np.arange(2, 32))]
    sweep = np.r_[0, 1, rng.permutation(np.arange(2, 27))]
    baseline = rng.uniform(0, 60, size=dims[1:])
    coarse = rng.integers(0, 6, size=dims)
    piston = coarse * 60.0 + baseline
    for e, k in enumerate(sweep):
        y, x = origin[e]
        piston[k] += 0.52 * temporal[e, (rows[:, None] + y) % 48, (cols + x) % 32]
    return {
        "piston_deg": (piston % 360).tolist(),
        "sweep": sweep.tolist(),
        "row_bus": rows.tolist(),
        "col_bus": cols.tolist(),
        "origins": origin.tolist(),
        "trim": [
            ["".join("+" if x > 0 else "-" for x in line) for line in epoch]
            for epoch in cmd
        ],
    }


def panel_record():
    result = []
    labels = "012345"
    for face, count, stride in SCANS:
        for k in range(count):
            orders = tap_map(k * stride, face)[:46, :64]
            code = 2 * orders[:, :, 0] + (orders[:, :, 1] > orders[:, :, 2])
            result.append(["".join(labels[q] for q in line) for line in code])
    return result


def quantization():
    # Preserve the smooth phase signal in the low spatial frequencies.
    table = np.array([2, 2, 3, 5, 9, 21, 34, 39, 48])
    idx = np.rint(np.hypot(*np.indices((8, 8)))).astype(int)
    q = table[np.minimum(idx, 8)].ravel().tolist()
    return [q, q]


def main():
    design, imaging = [
        np.random.default_rng(s) for s in np.random.SeedSequence(LOT_SEED).spawn(2)
    ]
    commands, answer = make_lot(design)
    phase, lay, settings = machine_settings(imaging)
    pressure, record = controls()
    answer.update(
        settings, **factory(), **record, panel=panel_record(), relay=relay_record()
    )
    directory = ROOT / "environment" / "assets"
    directory.mkdir(parents=True, exist_ok=True)
    (ROOT / "tests").mkdir(exist_ok=True)
    from reader import generate as optical

    optical.record(answer)
    optical.generate(directory, answer)
    (ROOT / "tests" / "gt.json").write_text(
        json.dumps({"primary": answer["primary"]}) + "\n"
    )
    cloth = np.random.default_rng(np.random.SeedSequence(LOT_SEED).spawn(3)[2])
    camera = np.random.default_rng(np.random.SeedSequence(LOT_SEED).spawn(4)[3])
    scans = [(face, i * stride) for face, count, stride in SCANS for i in range(count)]
    order = iter(camera.permutation(len(scans) * 6) + 1)
    for k in imaging.permutation(len(scans)):
        face, start = scans[k]
        img = render(commands, start, face, imaging, phase, cloth, lay, pressure)
        for field in fields(readout(img, start, face), camera):
            field.save(
                directory / f"scan_{next(order):02d}.jpg",
                qtables=quantization(),
                subsampling=0,
                optimize=True,
            )


if __name__ == "__main__":
    main()
