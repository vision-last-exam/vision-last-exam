"""Read the braid from photographs alone, independent of command generation."""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from assemble import assemble
from relay import restore


def guides(gray):
    # Black, nearly circular guide bores. Reject the long edges of the aperture.
    _, _, stats, center = cv2.connectedComponentsWithStats((gray < 22).astype("uint8"))
    width, height, area = stats[:, 2:].T
    margin = np.minimum(center[:, 0], gray.shape[1] - center[:, 0])
    holes = center[
        (area > 70)
        & (area < 180)
        & (np.abs(width - height) < 4)
        & (area > 0.6 * width * height)
        & (width < 16)
        & (margin < 100)
    ]
    assert len(holes) == 32
    left = holes[holes[:, 0] < gray.shape[1] / 2]
    right = holes[holes[:, 0] > gray.shape[1] / 2]
    return left[left[:, 1].argsort()], right[right[:, 1].argsort()]


def register(bgr):
    blue, _, red = bgr.astype(np.float32).mean(axis=0)[:100].mean(axis=0)
    rear = red > blue
    if rear:
        bgr = bgr[:, ::-1]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    left, right = guides(gray)
    # Calibrate the rigid frame. This transform does not undo the internal bow.
    ideal = np.array([[x, y, 1] for x in (0, 33) for y in range(16)])
    dx, dy, origin = np.linalg.lstsq(ideal, np.vstack([left, right]), rcond=None)[0]
    return bgr, rear, dx, dy, origin


def stokes(bgr):
    b, g, r = np.moveaxis(bgr.astype(np.float32), -1, 0)
    return (2 * r - g - b + 1j * np.sqrt(3.0) * (g - b)) / 3


def calibration(color, origin, dx, dy):
    """Fit doubled phase from the flat polarized frame before unwrapping the fabric."""

    def read(x, y):
        pts = (
            origin
            + ((x[..., None] + 0.5) / 43 + 0.5) * dx
            + ((y[..., None] + 0.5) / 60 - 0.5) * dy
        )
        return stokes(cv2.remap(color, pts.astype("float32"), None, cv2.INTER_LINEAR))

    xs = np.arange(-4, 1380)
    ys = np.arange(-12, 972)
    top, bottom = np.unwrap(np.angle(read(*np.meshgrid(xs, [-12, 971]))), axis=1)
    raw = np.unwrap(np.angle(read(*np.meshgrid([-3, 1378], ys[50:-50]))).T, axis=1)
    left, right = (np.polyval(np.polyfit(ys[50:-50], values, 1), ys) for values in raw)

    # Unwrap around the perimeter, then use the fourth side as a closure test.
    def anchor(curve, first):
        return curve + (2 * np.pi) * np.rint((first - curve[0]) / (2 * np.pi))

    left = anchor(left, top[0])
    right = anchor(right, top[-1])
    bottom = anchor(bottom, left[-1])
    assert abs(right[-1] - bottom[-1]) < 0.5
    anchors = np.concatenate(
        [np.stack([xs, np.full_like(xs, v)], 1) for v in [-12, 971]]
        + [np.stack([np.full_like(ys, v), ys], 1) for v in [-3, 1378]]
    )
    x, y = anchors.T
    A = np.stack([np.ones_like(x), x, y, x * y], 1)
    obs = np.hstack([top, bottom, left, right])
    fit = np.linalg.lstsq(A, obs, rcond=None)[0]
    return fit


def center(region, x0):
    lo = region.argmax(axis=1)
    hi = region.shape[1] - 1 - region[:, ::-1].argmax(axis=1)
    mid = (lo + hi) / 2
    width = hi - lo
    y = int(np.argmin(width[16:44])) + 16
    # The two outer arms are symmetric in the ideal frame.
    x = np.mean(mid[y + np.r_[-10:-6, 7:11]]) + x0
    return [x, y]


def fit(x, residual):
    weights = np.ones_like(residual)
    for _ in range(6):
        model = np.linalg.lstsq(x * weights[:, None], residual * weights, rcond=None)[0]
        weights = np.minimum(1.0, 0.9 / (1e-7 + abs(residual - x @ model)))
    return model


def modes(x, y, residual):
    # Select low frequency modes from the locations of the observed junctions.
    # A three-term plane is present throughout as a nuisance affine fit.
    selected = []
    candidates = [(a, b) for a in range(8) for b in range(-7, 8) if a > 0 or b > 0]
    for step in range(7):

        def error(mode):
            A = basis(x, y, selected + [mode])
            d = A @ np.linalg.lstsq(A, residual, rcond=1e-6)[0] - residual
            return np.sum(d * d)

        mode = min(candidates, key=error)
        A = basis(x, y, selected)
        d = A @ np.linalg.lstsq(A, residual, rcond=1e-6)[0] - residual
        if error(mode) > 0.82 * np.sum(d * d):
            break
        candidates.remove(mode)
        selected.append(mode)
    return selected


def basis(x, y, modes):
    # Low spatial frequencies for a guide-anchored crimp and bow. Both signs
    # allow for variations of orientation before the sections are chained.
    u = np.clip((x - 21) / (31 * 43), 0, 1)
    v = np.clip((y + 0.5) / 960, 0, 1)
    envelope = np.sin(np.pi * u) * np.sin(np.pi * v)
    args = [a * u + b * v for a, b in modes]
    return np.stack(
        [1 + 0 * u, u, v]
        + [envelope * f(np.pi * a) for a in args for f in (np.cos, np.sin)],
        -1,
    )


def profiles(rows, signal, probe=None):
    # All crossings share one nominal course grid. Estimate its deformation
    # robustly without using polarization angles or crossing identities.
    coords = [
        (x, y + 60 * k, X, 29.5 + 60 * k)
        for k, row in enumerate(rows)
        for n, X, (x, y) in row
        if n > 1
    ]
    x, y, X, Y = np.array(coords).T
    freq1 = modes(x, y, Y - y)
    freq2 = modes(x, Y, X - x)
    a = fit(basis(x, y, freq1), Y - y)
    b = fit(basis(x, Y, freq2), X - x)
    if probe is not None:
        return probe(signal, rows, freq1, freq2, a, b)
    dx, dy = np.meshgrid(np.arange(-6, 7), np.arange(-6, 7))
    targets = np.array(
        [(X, 29.5 + 60 * k) for k, row in enumerate(rows) for _, X, _ in row]
    )
    xx, yy = np.moveaxis(targets[:, None, None] + np.stack((dx, dy), 2), -1, 0)
    x, y = xx, yy
    for _ in range(12):
        x = xx - basis(x, yy, freq2) @ b
        y = yy - basis(x, y, freq1) @ a
    p = np.stack([x.ravel(), y.ravel()], -1).astype(np.float32).reshape(-1, 13, 2)
    src = np.stack([signal.real, signal.imag], axis=-1).astype(np.float32)
    v = cv2.remap(src, p, None, cv2.INTER_LINEAR).reshape(-1, 13, 13, 2)
    it = iter(v[..., 0] + 1j * v[..., 1])
    return [[(n, next(it)) for n, _, _ in row] for row in rows]


def decode(bgr, *, calibrated=True, probe=None):
    color, rear, dx, dy, origin = register(bgr)
    # Rectify at approximately native scale, 43 pixels per nominal lane
    # and 60 per course. Left and right half-pitch margins exclude the rails.
    y, x = np.mgrid[: 16 * 60, : 32 * 43]
    pts = (
        origin
        + ((x[..., None] + 0.5) / 43 + 0.5) * dx
        + ((y[..., None] + 0.5) / 60 - 0.5) * dy
    )
    aligned = cv2.remap(color, pts.astype("float32"), None, cv2.INTER_LINEAR)
    brightness = np.mean(aligned, axis=2).astype(np.float32)
    strip = cv2.GaussianBlur(brightness, (7, 7), 1.35)
    a, b, c, d = calibration(color, origin, dx, dy)
    corrected = stokes(aligned)
    if calibrated:
        corrected *= np.exp(-1j * (a + b * x + c * y + d * x * y))
    if rear:
        corrected = corrected.conj()
    signal = corrected
    rows = []
    for k, band in enumerate(strip.reshape(16, 60, -1)):
        # Extend the first and last row of visible cord over the aperture.
        band = band.copy()
        if k == 0:
            band[:7] = band[7]
        if k == 15:
            band[-7:] = band[-8]
        # The two open ends of a crossover merge into one connected region.
        # Its horizontal rank is inferred by counting openings, not position.
        for threshold in (61, 57, 65, 53, 69, 49, 73):
            _, labels, stats, _ = cv2.connectedComponentsWithStats(
                (band > threshold).astype("uint8")
            )
            objects = []
            for label, (x0, y0, w, h, area) in enumerate(stats[1:], 1):
                if h != len(band) or area < 350:
                    continue
                region = labels[:, x0 : x0 + w] == label
                starts = region[:, 1:] & ~region[:, :-1]
                runs = starts.sum(axis=1) + region[:, 0]
                count = int(np.median(runs[[1, 2, -2, -3]]))
                if count not in (1, 2, 3):
                    objects = []
                    break
                objects.append((region[2].argmax() + x0, count, x0, region))
            row = []
            for _, count, x0, region in sorted(objects, key=lambda item: item[0]):
                target = 21 + 43 * sum(n for n, _, _ in row) + 21.5 * (count - 1)
                row.append((count, target, center(region, x0) if count > 1 else (0, 0)))
            if sum(n for n, _, _ in row) == 32:
                break
        else:
            raise ValueError(f"ambiguous slot count at course {k}")
        rows.append(row)
    return bool(rear), profiles(rows, signal, probe)


def orient(views, *, calibrated=True):
    options = {}
    entries = {}
    for i, image in enumerate(views):
        rear, tile = decode(image, calibrated=calibrated)
        for turn, candidate in enumerate((image, image[::-1, ::-1])):
            side = rear ^ bool(turn)
            idx = (i, side)
            options[idx] = (
                [[(n, np.conj(u[::-1])) for n, u in row] for row in tile[::-1]]
                if turn
                else tile
            )
            blue, _, red = candidate[24:50, 250:-250].mean(axis=(0, 1))
            if red - blue > 60:
                assert side not in entries
                entries[side] = idx
    return options, entries


def shape(rows):
    return [[n for n, _ in row] for row in rows]


def chain(views, sections=None):
    options, entries = orient(views)
    seen = set()
    result = []
    for side, overlap, length in ((False, 3, 13), (True, 4, 14)):
        data = {k: tile for k, tile in options.items() if k[1] == side}
        head = entries[side]
        if sections is not None:
            sections.append((*head, 0))
        rows = list(data[head])
        seen.add(head[0])
        for _ in range(length - 1):
            nexts = [
                k
                for k, tile in data.items()
                if k[0] not in seen and shape(tile[:overlap]) == shape(rows[-overlap:])
            ]
            assert len(nexts) == 1, (head, nexts, len(rows))
            if sections is not None:
                sections.append((*nexts[0], len(rows) - overlap))
            (head,) = nexts
            seen.add(head[0])
            rows.extend(data[head][overlap:])
        assert len(rows) == 172
        result.append(rows)
    assert len(seen) == 27
    return result


def occupants(rows):
    lanes = list(range(32))
    for row in rows:
        p = 0
        for n, angle in row:
            ids = lanes[p : p + n]
            yield ids, angle
            lanes[p : p + n] = ids[::-1]
            p += n


xx, yy = np.meshgrid(np.arange(-6, 7), np.arange(-6, 7))
mask = xx**2 + yy**2 <= 36
ridge = np.sin(np.pi * xx[mask] / 9.5) ** 2


def infer_lays(planes):
    samples = [[] for _ in range(32)]
    for plane in planes:
        for ids, sample in occupants(plane):
            if len(ids) == 1:
                samples[ids[0]].append(sample[mask])
    result = []
    for obs in samples:
        v = np.mean(obs, axis=0)
        anchor = np.angle(v.mean()) / 2
        delta = np.angle(v * np.exp(-2j * anchor)) / 2
        bend, center = np.polyfit(ridge, delta, 1)
        result.append([anchor + center, bend])
    return np.array(result)


def predict(d):
    slope = d * 43 / 60 * np.pi / 2 * np.cos(yy[mask] * np.pi / 60)
    across = (xx[mask] - d * 43 / 2 * np.sin(yy[mask] * np.pi / 60)) / np.hypot(
        1, slope
    )
    deltas = np.arange(-1, 1.001, 0.25)
    return np.arctan(slope), np.sin(
        np.pi * (across[None, :] + deltas[:, None]) / 9.5
    ) ** 2


templates = {d: predict(d) for d in range(-2, 3)}


def decode_orders(plane, lays, errors=None, start=0):
    stream = occupants(plane)
    result = []
    for k, row in enumerate(plane):
        out = []
        for n, sample in row:
            ids, _ = next(stream)
            if k < start:
                continue
            obs = sample[mask]
            cost = []
            for j, tow in enumerate(ids):
                slope, relief = templates[n - 1 - 2 * j]
                nominal = slope + lays[tow, 0] + lays[tow, 1] * relief
                err = np.rad2deg(np.angle(obs * np.exp(-2j * nominal)) / 2)
                # Allow subpixel profile misalignment and a residual angle offset,
                # retaining a weak absolute-angle term to reject false axes.
                residual = np.var(err, axis=1) + 0.125 * np.mean(err, axis=1) ** 2
                cost.append(np.sqrt(residual.min()))
            if n > 1 and errors is not None:
                errors.append(sorted(cost)[:2])
            out.append((n, int(np.argmin(cost))))
        result.append(out)
    return result


def calibrated_lays(planes, peak):
    # Fit the absolute axes to their discrete settings. Use the full
    # edge and profile measurements to predict local ridge amplitudes.
    settings = np.arctan(np.pi * 43 / 60) * np.array([0.0, 1.0, -1.0])
    lays = infer_lays(planes)
    dist = abs(np.sin(lays[:, 0, None] - settings))
    return np.column_stack((settings[dist.argmin(axis=1)], peak))


def ledger(planes):
    lanes = list(range(32))
    over = [[0] * 32 for _ in lanes]
    for front, back in zip(*planes, strict=True):
        p = 0
        for (n, upper), (m, lower) in zip(front, back, strict=True):
            assert n == m
            if n > 1:
                assert upper != lower
                ids = lanes[p : p + n]
                order = [upper, *(set(range(n)) - {upper, lower}), lower]
                for i, u in enumerate(order):
                    for v in order[i + 1 :]:
                        over[ids[u]][ids[v]] += 1
                lanes[p : p + n] = ids[::-1]
            p += n
        assert p == 32
    return {"exit": [lanes.index(i) + 1 for i in range(32)], "over": over}


def reconstruct(views, diagnostics, tap_maps, audit=None, drive_checks=None):
    from digital import model, nominal
    from metrology import measure, slot_table
    from piston import match

    sections = []
    planes = chain(views, sections)
    peak, phase, amplitudes = measure(
        views, planes, sections, decode, register, basis, occupants, audit
    )
    lays = calibrated_lays(planes, peak)
    selected = [decode_orders(plane, lays) for plane in planes]
    answer = ledger(selected)
    tracks = slot_table(planes[0], occupants)
    from piston import blur
    from pressure import reading
    from rollers import program

    stats = np.zeros((2, 172, 32))
    for index, side, start in sections:
        view = views[index]
        flipped = register(view)[1] != side
        _, initial, raw, z = diagnostics[index]
        source = nominal(
            selected, tracks, peak, phase, lays, int(side), start, probe=True
        )
        pred, mask, deriv, code = model(
            view, z, source, side, flipped, register, decode, calibration, basis
        )
        evidence = match(raw, initial, pred, mask, view, guides, probe=True)
        stats[:, start : start + 16] += reading(
            blur(evidence, 0.65),
            blur(pred, 0.65),
            blur(deriv, 0.65),
            code,
            support=24,
            band=3,
        )
    gram, slope = stats
    assert gram.min() > 0
    observed = slope / gram
    commands, order, offsets = program(observed, gram, diagnostics=drive_checks)
    answer["indexing"] = offsets.tolist()
    order = np.roll(order, -order.argmin())
    answer["ring"] = (order + 1).tolist()
    answer["actuators"] = [
        "".join("+" if b > 0 else "-" for b in row) for row in commands
    ]
    physical = commands[:, order]
    tension = sum(
        np.roll(physical, (h, h * h + d), axis=(0, 1))
        for h in range(4)
        for d in range(-2, 3)
    )
    tension = np.take_along_axis(
        tension, (np.arange(32) + offsets[:, None]) % 32, axis=1
    )[:, np.argsort(order)]
    if drive_checks is not None:
        drive_checks.update(
            tension=tension, observed=observed, gram=gram, sections=sections
        )
    from trim import solve

    matrices = []
    for index, side, start in sections:
        view = views[index]
        flipped = register(view)[1] != side
        _, initial, raw, z = diagnostics[index]
        source = nominal(
            selected, tracks, peak, phase, lays, int(side), start, tension=tension
        )
        pred, mask, deriv, code = model(
            view, z, source, side, flipped, register, decode, calibration, basis
        )
        inverse, _ = match(raw, initial, pred, mask, view, guides, taps=tap_maps[index])
        if flipped:
            inverse = np.roll(inverse[::-1, ::-1], (1, 1), axis=(0, 1))
        forward = np.rad2deg(np.angle(inverse.conj().astype(np.complex128))) % 360
        matrices.append(forward.tolist())
    answer["trim"] = solve(matrices)["trim"]
    return answer, selected, amplitudes


if __name__ == "__main__":
    root = Path(sys.argv[1])
    views = assemble([root / f"scan_{i:02d}.jpg" for i in range(1, 163)])
    from bundles import unbundle

    views, _ = unbundle(views)
    diagnostics = []
    from wiring import correct, recover

    images = [restore(correct(v), guides, diagnostics) for v in views]
    answer, _, _ = reconstruct(images, diagnostics, list(map(recover, views)))
    bus = {k: answer[k] for k in ("ring", "indexing", "actuators", "trim")}
    Path(sys.argv[2]).write_text(json.dumps(bus) + "\n")
