"""Read 13 vein landmarks per survey JPEG using the public calibrations."""

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
cv.ipp.setUseIPP(False)
CENTER = np.array([730.0, 425.0])  # center of a crop containing the vein network
OFFSETS = np.mgrid[-32:33, -32:33][::-1].transpose(1, 2, 0) * 2.0


def rotation(theta):
    return np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])


def fit(src, dst):
    """Least-squares similarity. Row points p map to (p-CENTER) @ mat + origin."""
    x, y = src - src.mean(0), dst - dst.mean(0)
    v = x.T @ y
    a, b = (v[0, 0] + v[1, 1], v[0, 1] - v[1, 0]) / np.sum(x * x)
    mat = np.array([[a, b], [-b, a]])
    return mat, dst.mean(0) + (CENTER - src.mean(0)) @ mat


def sample(img, size, step, mat, origin):
    """Resample around origin on a rotated grid, respecting pixel centers."""
    linear = mat.T * step
    affine = np.c_[linear, origin - linear @ ((np.array(size) - 1) / 2)]
    return cv.warpAffine(
        img,
        affine,
        size,
        flags=cv.WARP_INVERSE_MAP | cv.INTER_LINEAR,
        borderMode=cv.BORDER_REPLICATE,
    )


def crop(img, p, radius, step=2):
    center = (p - CENTER) / step + (np.array(img.shape[::-1]) - 1) / 2
    return cv.getRectSubPix(img, (2 * radius + 1,) * 2, tuple(center))


def blur(a, sigma):
    return cv.GaussianBlur(a, (0, 0), sigma)


def coarse(img):
    """Clip both camera padding and saturated dark patches for alignment."""
    a = img.astype(np.float32)
    a[a > 235] = 214
    return blur(np.clip(a, 136.0, 218.0), 3.71)


def pose(img, template):
    """Coarse and fine searches for rotation, isotropic scale and translation."""
    sm = coarse(img)
    mat, origin = np.eye(2), CENTER
    for step, angle, count, margin in [(14, 0.037, 10, 12), (7, 0.008, 4, 6)]:
        w, h = 155 // (step // 7), 69 // (step // 7)
        pat = cv.resize(template, (w, h), interpolation=cv.INTER_AREA)
        best = -np.inf
        for t in np.arange(-count, count + 1) * angle:
            rot = rotation(t) @ mat
            for scale in 1 + np.arange(-3, 4) * angle * 1.45:
                trial = scale * rot
                a = sample(sm, (w + 2 * margin, h + 2 * margin), step, trial, origin)
                scores = cv.matchTemplate(a, pat, cv.TM_CCOEFF_NORMED)
                _, score, _, loc = cv.minMaxLoc(scores)
                if score > best:
                    best = score
                    choice = trial, origin + ((np.array(loc) - margin) * step) @ trial
        mat, origin = choice
    return mat, origin


def open_veins(a):
    """Fill light spaces between two dark edges of a translucent vein."""
    return cv.morphologyEx(
        a, cv.MORPH_OPEN, cv.getStructuringElement(cv.MORPH_ELLIPSE, (7, 7))
    )


def maps(img, mat, origin):
    a = sample(img, (660, 330), 2, mat, origin).astype(np.float32)
    a[a > 235] = 215
    gray = blur(a, 1.2)
    high = gray - blur(gray, 7.0)
    contrast = np.clip(high / np.sqrt(blur(high * high, 5.0) + 9.0), -1.9, 1.9)
    filled = blur(open_veins(blur(a, 0.8)), 1.1)
    f = filled - blur(filled, 7.0)
    return contrast, np.tanh(f / np.sqrt(blur(f * f, 6.0) + 6.0))


def native(img, mat, origin):
    """Two native-resolution channels with different contrast saturation."""
    a = sample(img, (1320, 660), 1, mat, origin).astype(np.float32)
    a[a > 235] = 215
    a = blur(a, 1.7)

    def smooth(x):
        for _ in range(3):
            x = cv.blur(x, (21, 21))
        return x

    h = a - smooth(a)
    band = h / np.sqrt(smooth(h * h) + 4.0)
    return band, np.tanh(1.8 * band)


def correlate(query, template, width, step=2):
    """Sliding, Gaussian-windowed normalized cross-correlation."""
    g = cv.getGaussianKernel(len(template), width / step, cv.CV_32F)
    w = g @ g.T
    centered = template - (template * w).sum()
    kernel = centered * w / np.sqrt((centered**2 * w).sum() + 1e-6)
    numerator = cv.matchTemplate(query, kernel, cv.TM_CCORR)
    var = cv.matchTemplate(query * query, w, cv.TM_CCORR)
    var -= cv.matchTemplate(query, w, cv.TM_CCORR) ** 2
    return numerator / np.sqrt(np.maximum(var, 1e-4))


def shape_precision(shapes):
    """Covariance shrinkage, with extra variability for errors of pose."""
    flat = np.array(shapes).reshape(len(shapes), -1)
    cov = np.cov(flat.T)
    cov = 0.55 * cov + 0.45 * np.diag(np.diag(cov) + 5.0)
    xy = np.mean(shapes, axis=0) - CENTER
    trans = np.tile(np.eye(2), (13, 1))
    cov += 100 * trans @ trans.T
    cov += 0.026**2 * np.outer(xy, xy)
    perp = xy @ rotation(np.pi / 2)
    cov += 0.015**2 * np.outer(perp, perp)
    return np.linalg.inv(cov).reshape(13, 2, 13, 2)


def localize(scores, precision):
    """Approximate conditional means using image and shape evidence."""
    temperature = np.full(13, 0.018)
    temperature[[2, 6, 11, 12]] = 0.034
    grid = OFFSETS.reshape(-1, 2)
    z = scores.reshape(13, -1)
    data = (z - z.max(1, keepdims=True)) / temperature[:, None]
    k = np.arange(13)
    own = precision[k, :, k, :]
    penalty = 0.5 * np.einsum("ni,kij,nj->kn", grid, own, grid)
    posterior = data - np.sum(grid**2, axis=1) / 400.0
    for _ in range(8):
        prob = np.exp(posterior - posterior.max(1, keepdims=True))
        loc = (prob @ grid) / prob.sum(1, keepdims=True)
        others = np.einsum("ijkl,kl->ij", precision, loc) - np.einsum(
            "ijk,ik->ij", own, loc
        )
        posterior = data - penalty - others @ grid.T
    return loc


def tip_map(img, mat, center):
    a = sample(img, (229, 229), 2, mat, center).astype(np.float32)
    a[a > 235] = 215
    a = blur(open_veins(blur(a, 0.9)), 1.6)
    h = a - blur(a, 6.0)
    return np.tanh(h / np.sqrt(blur(h * h, 7.0) + 5.0))


def tip_offset(img, mat, center, template, contrast, expected):
    """Search farther along the leading edge, allowing local changes of angle."""
    q = tip_map(img, mat, center)[16:213, 16:213]
    score = np.maximum.reduce(
        [
            correlate(
                q, sample(template, (77, 77), 1, rotation(t), np.array([38, 38])), 29.0
            )
            - 0.04 * (t / 0.24) ** 2
            for t in (-0.24, -0.12, 0.0, 0.12, 0.24)
        ]
    )
    # Give the descending branch extra weight, so a continuous margin alone
    # does not explain the fork. Positive side lobes help remove background.
    kernel = np.zeros_like(template)
    for dx in range(8, 49, 2):
        dy = 7 + 0.65 * dx - 0.004 * (dx - 25) ** 2
        v = np.arange(-38, 39) * 2 - dy
        kernel[:, 38 + dx // 2] = np.exp(-0.5 * (v / 17) ** 2) - 2.4 * np.exp(
            -0.5 * (v / 7) ** 2
        )
    branch = cv.matchTemplate(
        crop(contrast, expected, 98), kernel / np.abs(kernel).sum(), cv.TM_CCORR
    )
    y, x = np.mgrid[-60:61, -60:61] * 2
    score = score + 0.12 * branch - 0.018 * (x / 80) ** 2 - 0.013 * (y / 25) ** 2
    i, j = np.unravel_index(score.argmax(), score.shape)
    weight = np.exp(
        (score - score.max()) / 0.024 - ((x - x[i, j]) ** 2 + (y - y[i, j]) ** 2) / 320
    )
    return np.array([(weight * x).sum(), (weight * y).sum()]) / weight.sum()


def cross_offsets(contrast, expected, raw_scores):
    """Jointly locate landmarks 10 and 11 and their short connecting vein."""
    vein = crop(contrast, expected, 72)
    y, x = np.mgrid[-32:33, -32:33].astype("float32") + 72
    line = 0.0
    for dx in (10.0, 16.0, 22.0):
        for t in (0.22, 0.36, 0.50, 0.64, 0.78):
            yy = y + 29.5 * t
            xx = x + 0.5 * dx * t - 0.7

            def at(offset, xx=xx, yy=yy):
                return cv.remap(
                    vein,
                    xx + offset,
                    yy,
                    cv.INTER_LINEAR,
                    borderMode=cv.BORDER_REPLICATE,
                )

            line += 0.5 * (at(7) + at(-7)) - at(0)
    a = np.tensordot([0.16, 0.58, 0.26], raw_scores[9], axes=1) + 0.13 * line / 15
    b = np.tensordot([0.10, 0.50, 0.40], raw_scores[10], axes=1)
    penalty = 0.5 * np.sum((OFFSETS / [24.0, 13.0]) ** 2, axis=2)
    e = np.exp((a - a.max()) / 0.025 - 0.60 * penalty)
    f = np.exp((b - b.max()) / 0.025 - 0.40 * penalty)

    # Gaussian convolution marginalizes over the other endpoint with a
    # 6-pixel tolerance in the expected difference vector.
    def marginal(p, q):
        return p * cv.GaussianBlur(q, (25, 25), 3.0, borderType=cv.BORDER_CONSTANT)

    def local_mean(p, center):
        p = p * np.exp(-np.sum((OFFSETS - center) ** 2, axis=-1) / 250.0)
        return (p[..., None] * OFFSETS).sum((0, 1)) / p.sum()

    top = marginal(e, f)
    mode = OFFSETS[np.unravel_index(top.argmax(), top.shape)]
    first = local_mean(top, mode)
    second = local_mean(marginal(f, e), first)
    return np.array([first, second])


def refine(img, initial, templates, mean):
    """Estimate subpixel displacements in small native-resolution neighborhoods."""
    m, d = fit(mean, initial)
    pos = (initial - d) @ np.linalg.inv(m) + CENTER
    features = native(img, m, d)
    y, x = np.mgrid[-10:11, -10:11]
    # Narrow windows target inner corners, broader ones include all three
    # branches of a junction. Widths are in canonical pixels.
    widths = [11, 5.5, 14, 7, 13, 12, 12, 9, 10, 13, 15, 13, 16]
    result = initial.copy()
    for k, point in enumerate(pos):
        scores = [
            correlate(crop(ch, point, 37, 1), t, widths[k], 1)
            for ch, t in zip(features, templates[k])
        ]
        score = 0.4 * scores[0] + 0.6 * scores[1]
        w = np.exp((score - score.max()) / 0.032 - (x * x + y * y) / 18.0)
        result[k] += np.array([(w * x).sum(), (w * y).sum()]) @ m / w.sum()
    return result


def weak_branch(img, pos, mean):
    """For faint or missing 7-to-12 veins, stabilize along the visible veins."""
    m, _ = fit(mean, pos)
    inv = np.linalg.inv(m)
    endpoint = (pos[11] - pos[6]) @ inv
    a = sample(img, (193, 193), 1, m, pos[6] + [20, 40] @ m).astype(np.float32)
    gray = blur(a, 2.0)
    h = gray - blur(gray, 10.0)
    band = h / np.sqrt(cv.blur(h * h, (19, 19)) + 4.0)
    t, x = np.meshgrid(np.linspace(0.22, 0.78, 17), np.arange(-28.0, 29.0))
    xy = (
        t[..., None] * endpoint
        + np.stack([x - 5 * np.sin(t * np.pi), x * 0], axis=-1)
        + [76, 56]
    )
    profile = cv.remap(band, xy.astype("float32"), None, cv.INTER_LINEAR)
    strength = -profile[17:40].mean(axis=1).min()
    weight = np.clip((0.85 - strength) / 0.50, 0.0, 1.0)
    for k, tangent in [(6, [1.0, -0.21]), (11, [1.0, -0.86])]:
        direction = np.array(tangent) / np.linalg.norm(tangent)
        residual = (pos[k] - pos[7]) @ inv - (mean[k] - mean[7])
        pos[k] -= 0.55 * weight * (residual @ direction) * (direction @ m)
    return pos


def translucent(img, pos, mean, templates, quality):
    """Handle translucent veins visible mainly as two thin dark outlines."""
    # In this regime the image resembles the edges of a typical reference
    # more than its intensity. Use the magnitude of its gradient to model it.
    weight = np.clip((0.80 - quality) / 0.10, 0.0, 0.90)
    if weight == 0:
        return pos
    m, d = fit(mean, pos)
    contrast, _ = maps(img, m, d)
    y, x = np.mgrid[-25:26, -25:26] * 2
    for k in range(1, 12):
        t = templates[k, 0]
        gx = cv.Sobel(t, cv.CV_32F, 1, 0)
        gy = cv.Sobel(t, cv.CV_32F, 0, 1)
        outline = 0.45 * t - np.hypot(gx, gy)
        point = (pos[k] - d) @ np.linalg.inv(m) + CENTER
        response = correlate(crop(contrast, point, 51), outline, 22.0)
        radius = 35 if quality < 0.70 and k in (2, 3, 4) else 16
        z = response - 0.05 * (x / radius) ** 2 - 0.14 * (y / 12) ** 2
        i, j = np.unravel_index(z.argmax(), z.shape)
        w = np.exp(
            (z - z.max()) / 0.027 - ((x - x[i, j]) ** 2 + (y - y[i, j]) ** 2) / 140
        )
        shift = np.array([(x * w).sum(), (y * w).sum()]) / w.sum()
        pos[k] += weight * shift @ m
    return pos


def notch(img, pos, mean):
    """Refine point 13 from the change of slope along the lower outline."""
    m, _ = fit(mean, pos)
    a = sample(img, (181, 161), 1, m, pos[12]).astype(np.float32)
    a[a > 235] = np.percentile(a[a < 235], 93)
    a = blur(a, 1.3)
    dark = cv.blur(
        np.clip((np.percentile(a[100:], 84) - a - 1.0) / 10.0, 0.0, 1.0), (5, 3)
    )
    # Favor a sustained change to bright background below the boundary.
    edge = sum(np.roll(dark, n, axis=0) for n in (2, 4, 8, 15, 23)) * 0.2
    edge -= sum(np.roll(dark, -n, axis=0) for n in (2, 5, 9, 14, 18)) * 0.2
    x = np.arange(-90, 91)
    expected = 80 + np.where(x < 0, -0.47 * x, -0.14 * x)
    edge -= 0.0005 * (np.arange(161)[:, None] - expected) ** 2
    y = np.argmax(edge, axis=0) - 80
    offsets = np.arange(-36, 37)
    window = np.arange(-30, 31)
    trace = y[90 + offsets[:, None] + window] + 0.29 * window
    middle = trace[:, 28:33].mean(1)
    bend = 0.5 * (trace[:, :14].mean(1) + trace[:, -14:].mean(1)) - middle
    score = bend - np.sqrt(0.025 * ((offsets / 2.0) ** 2 + middle**2))
    i = score.argmax()
    dx = offsets[i]
    dy = y[90 + dx] - 4.0
    if score[i] > 2.8 and abs(dy) < 7:
        pos[12] += np.array([0.75 * (dx - 1), 0.25 * dy - 0.10 * dx]) @ m
    return pos


class Atlas:
    """Mean view, landmark-centered reference patches and shape distribution."""

    def __init__(self, images, landmarks):
        self.mean = landmarks.mean(0)
        views, shapes, patches, tips, refined = [], [], [], [], []
        for img, points in zip(images, landmarks):
            m, d = fit(self.mean, points)
            coords = (points - d) @ np.linalg.inv(m) + CENTER
            shapes.append(coords)
            views.append(sample(coarse(img), (155, 69), 7, m, d))
            coarse_channels = maps(img, m, d)
            fine_channels = native(img, m, d)
            patches.append([[crop(x, p, 26) for x in coarse_channels] for p in coords])
            refined.append([[crop(x, p, 27, 1) for x in fine_channels] for p in coords])
            tips.append(tip_map(img, m, points[0])[76:153, 76:153])
        self.view = np.mean(views, axis=0)
        self.precision = shape_precision(shapes)
        self.patches = np.mean(patches, axis=0)
        self.tips = np.mean(tips, axis=0)
        self.refined = np.mean(refined, axis=0)

    def measure(self, img):
        m, d = pose(img, self.view)
        contrast, filled = maps(img, m, d)
        raw, opaque = [], []
        for p, (template, thick) in zip(self.mean, self.patches):
            query = crop(contrast, p, 58)
            raw.append(
                [correlate(query, template, width) for width in (8.0, 14.0, 22.0)]
            )
            opaque.append(correlate(crop(filled, p, 58), thick, 19.0))
        raw = np.array(raw)
        weights = np.tile([0.4, 0.45, 0.15], (13, 1))
        weights[[0, 2, 10, 11, 12]] = [0.12, 0.41, 0.47]
        weights[[1, 3, 4]] = [0.55, 0.4, 0.05]
        score = (raw * weights[:, :, None, None]).sum(1)
        quality = score[3:12].max((1, 2)).mean()
        mix = np.clip(0.12 + (0.80 - quality) * 5.0, 0.12, 0.78) * np.ones((13, 1, 1))
        mix[[1, 3, 4]] = np.minimum(mix[[1, 3, 4]], 0.40)
        loc = localize(score * (1.0 - mix) + mix * np.array(opaque), self.precision)
        loc[0] = tip_offset(
            img, m, (self.mean[0] - CENTER) @ m + d, self.tips, contrast, self.mean[0]
        )
        loc[9:11] = cross_offsets(contrast, self.mean[9], raw)
        initial = (self.mean + loc - CENTER) @ m + d
        result = refine(img, initial, self.refined, self.mean)
        result = weak_branch(img, result, self.mean)
        result = translucent(img, result, self.mean, self.patches, quality)
        return notch(img, result, self.mean)


def read(prefix, number):
    path = f"{prefix}{number:03}.jpg"
    img = cv.imread(path, cv.IMREAD_GRAYSCALE)
    if img is None or img.shape != (864, 1344):
        raise ValueError(path)
    return img


def survey(calibration):
    coords = np.asarray(calibration, dtype=float)
    refs = [read("ref", i + 1) for i in range(len(coords))]
    model = Atlas(refs, coords)
    data = np.array([model.measure(read("w", i)) for i in range(1, 181)])
    assert data.shape == (180, 13, 2)
    assert np.isfinite(data).all() and (data >= 0).all() and (data <= [1343, 863]).all()
    return data.round(6)
