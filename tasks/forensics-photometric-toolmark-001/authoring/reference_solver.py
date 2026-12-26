"""Offline photometric stereo and open-set matching. The sole input is the reel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.fft import fft2, ifft2, fftfreq, irfft, rfft
from scipy.ndimage import gaussian_filter1d
from scipy.signal.windows import tukey

LABELS = list("ABCDEFGH") + ["OUT"]
Y, X = np.indices((320, 320), dtype=np.float32) - 159.5
R2 = X**2 + Y**2
ROI = R2 < 154**2


def views(path):
    cap = cv2.VideoCapture(str(path))
    try:
        assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS) - 18) < 1e-5
        for _ in range(112):
            images = []
            for _ in range(18):
                ok, frame = cap.read()
                assert ok and frame.shape == (320, 320, 3)
                images.append(frame[:, :, 0])
            yield np.stack(images)
        assert not cap.read()[0]
    finally:
        cap.release()


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


def weighted_fit(design, data, weights):
    """Batched 3-parameter weighted ridge fits, with one mask per column."""
    products = [(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]
    a, b, c, d, e, f = np.stack([design[:, i]*design[:, j] for i, j in products]) @ weights
    u, v, w = design.T @ (weights * data)
    a += .008
    b += .008
    c += .008
    det = a*b*c - d*d*c - e*e*b - f*f*a + 2*d*e*f
    return np.array([
        (b*c-f*f)*u + (e*f-c*d)*v + (d*f-b*e)*w,
        (e*f-d*c)*u + (a*c-e*e)*v + (d*e-a*f)*w,
        (d*f-e*b)*u + (d*e-a*f)*v + (a*b-d*d)*w,
    ]) / np.maximum(det, 1e-8)


def rank_three(frames):
    """Estimate diffuse illumination and scaled normals up to a change of basis."""
    pixels = frames[:, ROI].astype(np.float32)
    glare = (pixels >= 226).mean(1)
    use = glare < .04
    if use.sum() < 5:
        use = np.argsort(glare)[:5]
    pixels = pixels[use]
    mask = ((pixels > 9) & (pixels < 226)).astype(np.float32)
    # Estimate flash gains and albedo. Row/column rescaling preserves rank.
    data = np.clip(pixels - 5, 0, 210)
    data /= np.maximum(data.mean(axis=1, keepdims=True), 8)
    data /= np.maximum(data.mean(axis=0, keepdims=True), .25)
    data = np.clip(data, 0, 2.5)

    # Jointly fit a lighting subspace and diffuse factors on a sparse sample.
    # Cauchy weights suppress shadows and nonlinear, unsaturated glints.
    sample, valid = data[:, ::5].copy(), mask[:, ::5].copy()
    light = np.linalg.eigh(sample @ sample.T)[1][:, -3:][:, ::-1].copy()
    factors = light.T @ sample
    for _ in range(3):
        weights = valid / (1 + ((light @ factors - sample) / .09)**2)
        factors = weighted_fit(light, sample, weights)
        light = weighted_fit(factors.T, sample.T, weights.T).T
        light = np.linalg.qr(light)[0]
        factors = light.T @ sample
    factors = weighted_fit(light, data, mask)
    weights = mask / (1 + ((light @ factors - data) / .075)**2)
    factors = weighted_fit(light, data, weights)
    factors /= np.maximum(np.linalg.norm(factors, axis=0), .15)
    return factors[1:] * 90


def integrable(field):
    # In the shallow relief approximation the last two factors are a linear
    # mixture of slopes. Find a 2x2 unmixing matrix by minimizing dy(p)-dx(q).
    smooth = cv2.GaussianBlur(field, (7, 7), 1.35)
    dx = cv2.Sobel(smooth, cv2.CV_32F, 1, 0, ksize=3)
    dy = cv2.Sobel(smooth, cv2.CV_32F, 0, 1, ksize=3)
    constraints = np.concatenate([dy, -dx], axis=2)[R2 < 138**2]
    constraints /= np.sqrt((constraints**2).sum(1, keepdims=True) + 60)
    mix = np.linalg.eigh(constraints.T @ constraints)[1][:, 0].reshape(2, 2)
    slopes = field @ mix.T

    # Fix the generalized bas-relief gauge for comparison. Remove tilt,
    # orient the convex side outwards and set a common RMS. Absolute height
    # and metric slope cannot be recovered this way.
    mid = R2 < 130**2
    slopes -= slopes[mid].mean(0)
    if (slopes[:, :, 0]*X + slopes[:, :, 1]*Y)[mid].sum() < 0:
        slopes *= -1
    slopes *= 20 / max(float(slopes[mid].std()), 1e-4)
    slopes *= np.clip((154 - np.sqrt(R2)) / 9, 0, 1)[:, :, None]
    # Orthogonally project onto the gradient of a single scalar potential.
    fx = fftfreq(320).astype(np.float32)[None, :]
    fy = fx.T
    numerator = fft2(slopes[:, :, 0])*fx + fft2(slopes[:, :, 1])*fy
    potential = numerator / np.maximum(fx*fx + fy*fy, 1e-8)
    return np.stack([ifft2(potential*fx).real, ifft2(potential*fy).real], axis=-1)


def direction(detail):
    # Robust structure tensor, then refine the dominant transverse axis
    # with a radially tapered angular power spectrum away from the aperture.
    gx = cv2.Sobel(detail, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(detail, cv2.CV_32F, 0, 1, ksize=3)
    weight = (R2 < 144**2) / ((gx**2 + gy**2).sum(2) + 400)
    tensor = np.array([[np.sum(weight * (a*b).sum(2)) for b in (gx, gy)] for a in (gx, gy)])
    u, v = np.linalg.eigh(tensor)[1][:, -1]
    initial = np.rad2deg(np.arctan2(u, v)) % 180
    window = np.sqrt(np.maximum(1 - R2 / 147**2, 0))
    spectrum = np.fft.fft2(detail * window[:, :, None], axes=(0, 1))
    power = (np.abs(np.fft.fftshift(spectrum, axes=(0, 1)))**2).sum(2)
    fy, fx = np.indices((320, 320)) - 160
    azimuth = np.rad2deg(np.arctan2(fx, fy)) % 180
    radius = np.hypot(fx, fy)
    keep = (radius > 7) & (radius < 52)
    bins = (np.rint(azimuth[keep]) % 180).astype(int)
    hist = np.bincount(bins, weights=power[keep] * np.sqrt(radius[keep]), minlength=180)
    likelihood = gaussian_filter1d(hist, 2, mode="wrap")
    prior = (np.arange(180) - initial + 90) % 180 - 90
    return float(np.argmax(likelihood * np.exp(-.5 * (prior / 18)**2)))


def extract_signature(field):
    smooth = cv2.GaussianBlur(field, (25, 25), 4)
    theta = direction(field - smooth)
    across = X*np.sin(np.deg2rad(theta)) + Y*np.cos(np.deg2rad(theta))
    phase = np.sum(smooth * (across * (R2 < 130**2))[:, :, None], axis=(0, 1))
    transverse = (field @ unit(phase)).astype(np.float32)
    transform = cv2.getRotationMatrix2D((159.5, 159.5), -theta, 1)
    patch = cv2.warpAffine(transverse, transform, (320, 320))[40:280, 70:250]
    band = gaussian_filter1d(patch, .5, axis=0) - gaussian_filter1d(patch, 3.4, axis=0)
    band /= np.sqrt(gaussian_filter1d(band**2, 12, axis=0) + 2)
    traces = np.stack([s.mean(axis=1) for s in np.array_split(band, 10, axis=1)])
    traces /= np.sqrt(gaussian_filter1d(traces**2, 12) + .06)
    return unit(traces * tukey(len(patch), .08).astype(np.float32))


def signature(frames, parity=None):
    stack = frames if parity is None else frames[parity::2]
    field = np.zeros((320, 320, 2), np.float32)
    field[ROI] = rank_three(stack).T
    field = cv2.GaussianBlur(field, (5, 5), .83)
    return extract_signature(integrable(field))


def similarities(queries, refs):
    """Maximum common-offset correlation over three adjoining axial strips."""
    width, lag, n = queries.shape[-1], 80, 320
    ix = np.arange(width, dtype=np.float32)
    pitch = np.arange(.84, 1.19, .018).astype(np.float32)
    center = (width - 1) / 2
    grid = (ix[None] - center) * pitch[:, None] + center
    rf = rfft(refs, n=n).conj()

    def compare(query):
        best = 0
        # The estimated transverse axis is unsigned. Reversing that axis
        # reverses the sign of its normal component as well.
        for traces in (query, -query[::-1, ::-1]):
            warped = np.array([np.interp(grid, ix, row, left=0, right=0) for row in traces],
                              dtype=np.float32).transpose(1, 0, 2)
            fq = rfft(unit(warped), n=n)
            for dx in range(-3, 4):
                left, right = max(0, dx), max(0, -dx)
                corr = irfft(rf[None, :, left:10-right, :] * fq[:, None, right:10-left, :], n=n)
                triples = (corr[:, :, 2:] + corr[:, :, 1:-1] + corr[:, :, :-2]) / 3
                best = np.maximum(best, np.maximum(triples[..., -lag:].max((0, 2, 3)),
                                                  triples[..., :lag+1].max((0, 2, 3))))
        return best

    with ThreadPoolExecutor(3) as pool:
        return np.stack(list(pool.map(compare, queries)))


def calibrate(matrix):
    """Remove each query and reference's normal affinity to unrelated lands."""
    size = matrix.shape[1]
    typical = .5 * (np.median(matrix, axis=1, keepdims=True)
                    + np.median(matrix[:size], axis=0, keepdims=True))
    normalized = (matrix - typical) / np.maximum(1 - typical, 1e-8)
    group = np.arange(size) // 6
    gallery = normalized[:size][group[:, None] != group[None, :]]
    median = np.median(gallery)
    mad = np.median(np.abs(gallery - median)) * 1.4826
    cutoff = float(median + mad * 4)
    return normalized, cutoff


def classify(matrix):
    normalized, cutoff = calibrate(matrix)
    scores = normalized[48:].reshape(64, 8, 6).max(axis=2)
    scores = np.column_stack([scores, np.full(64, cutoff)])
    answer, evidence = {}, {}
    for i, row in enumerate(scores, 1):
        first, second = np.argsort(-row)[:2]
        key = f"Q{i:02}"
        answer[key] = LABELS[first]
        evidence[key] = {"label": LABELS[first], "runner_up": LABELS[second],
                         "margin": float(row[first] - row[second]),
                         "scores_A_to_H": row[:8].tolist()}
    return {"assignments": answer}, {"cutoff": cutoff, "queries": evidence}


def infer(video, parity=None):
    profiles = np.stack([signature(frames, parity) for frames in views(video)])
    return classify(similarities(profiles, profiles[:48]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", nargs="?", type=Path, default=Path("/workspace"))
    parser.add_argument("--answer", type=Path, default=Path("/workspace/answer.json"))
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    prediction, audit = infer(args.assets / "inspection_reel.mp4")
    args.answer.write_text(json.dumps(prediction, indent=2) + "\n")
    if args.audit:
        args.audit.write_text(json.dumps(audit, indent=2) + "\n")
