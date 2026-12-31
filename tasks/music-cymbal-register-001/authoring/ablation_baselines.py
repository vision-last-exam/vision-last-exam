"""Run audiovisual baselines against the two public inputs. No label files are read."""

import argparse
import itertools
import json
from pathlib import Path

import evidence
import numpy as np
from scipy.fft import dct
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

DELAYS = np.array(list(evidence.DELAYS))
FS, HOP, NFFT = 22050, 49, 512


def stft(x):
    rows = np.lib.stride_tricks.sliding_window_view(x, NFFT, axis=-1)[:, ::HOP]
    z = abs(np.fft.rfft(rows * np.hanning(NFFT)))
    return z[:, :, 2:229]


def normalized(x):
    return (x - x.mean(axis=1, keepdims=True)) / (x.std(axis=1, keepdims=True) + 1e-9)


def multiscale_rms(x, mag):
    """Positive rises across four integration times in sample-domain power."""
    blocks = x.reshape(len(x), -1, HOP)
    power = (blocks**2).mean(2)
    score = 0.0
    for sigma in (1.5, 3, 6, 10):
        envelope = np.log(gaussian_filter1d(power, sigma, axis=1) + 0.02 * power.mean())
        score += normalized(np.gradient(envelope, axis=1).clip(0))
    t = (np.arange(score.shape[1]) + 0.5) * HOP / 735
    return t, score


def timeline(mag):
    return (np.arange(mag.shape[1]) * HOP + NFFT / 2) / 735


def superflux(x, mag):
    """Spectral flux with vibrato suppression and a local baseline."""
    log = np.log1p(10 * mag / mag.mean(axis=(0, 1)))
    past = maximum_filter1d(log, 3, axis=2)
    strength = 0.0
    for lag in (4, 8, 12):
        change = (log[:, lag:] - past[:, :-lag]).clip(0).mean(2)
        novelty = np.pad(change, ((0, 0), (lag // 2, lag // 2)))
        strength += normalized(novelty - 0.65 * gaussian_filter1d(novelty, 16, axis=1))
    return timeline(mag), strength


def factorization(x, mag):
    """Joint NMF across four slots, followed by component-wise onset detection."""
    v = mag.reshape(-1, mag.shape[-1]).T
    v = np.sqrt(v / (v.mean(axis=1, keepdims=True) + 1e-8))
    rng = np.random.default_rng(19)
    strengths = []
    for rank in (10, 20):
        basis = rng.random((len(v), rank)) + 0.05
        acts = rng.random((rank, v.shape[1])) + 0.05
        for _ in range(65):
            acts *= (basis.T @ v) / ((basis.T @ basis) @ acts + 1e-9)
            basis *= (v @ acts.T) / (basis @ (acts @ acts.T) + 1e-9)
            scale = np.linalg.norm(basis, axis=0)
            basis /= scale
            acts *= scale[:, None]
        h = acts.T.reshape(len(x), -1, rank)
        h = gaussian_filter1d(h, 2.8, axis=1)
        rise = np.gradient(h, axis=1).clip(0)
        strengths.append(normalized(np.linalg.norm(rise, axis=2)))
    return timeline(mag), sum(strengths)


def mfcc_chroma_prediction(x, mag):
    """Use positive-power spectral surprises relative to a ridge autoregression."""
    hz = np.arange(2, 229) * FS / NFFT
    mel = 2595 * np.log10(1 + hz / 700)
    knots = np.linspace(mel.min(), mel.max(), 40)
    weights = (1 - abs(mel[:, None] - knots[1:-1]) / (knots[1] - knots[0])).clip(0)
    bands = mag**2 @ weights
    cepstra = dct(np.log(bands + 1e-5 * bands.mean()), norm="ortho", axis=2)[:, :, :16]
    notes = np.mod(np.rint(69 + 12 * np.log2(hz / 440)).astype(int), 12)
    chroma = mag @ np.eye(12)[notes]
    chroma /= chroma.sum(2, keepdims=True) + 1e-8
    features = np.concatenate((cepstra, chroma), axis=2)
    features = gaussian_filter1d(normalized(features), 2, axis=1)
    # Cross-validation by section. Never fit on the section being scored.
    past = np.concatenate([features[:, 16 - k : features.shape[1] - k] for k in (4, 8, 16)], axis=2)
    future = features[:, 16:]
    curves = []
    for j in range(len(x)):
        train = np.arange(len(x)) != j
        a = past[train].reshape(-1, past.shape[2])
        b = future[train].reshape(-1, future.shape[2])
        coef = np.linalg.solve(a.T @ a + 5 * np.eye(a.shape[1]), a.T @ b)
        residual = future[j] - past[j] @ coef
        surprise = np.linalg.norm(residual, axis=1)
        curves.append(surprise * (future[j, :, 0] - past[j, :, 0]).clip(0) ** 0.5)
    return timeline(mag)[14:-2], np.array(curves)


def routing(video, scores):
    """Optimize panel, delay, mute, cyclic order and slot capacities jointly.

    Rank the resulting attacks in a second pass. This ablates one-to-one
    assignment to the detected peaks while retaining all edit rules.
    """
    from scipy.optimize import Bounds, LinearConstraint, milp

    triples = list(itertools.combinations(range(4), 3))
    options = []
    constraints = []
    for p, d, slots in itertools.product(range(12), range(12), triples):
        # A locally inferior choice with the same panel, delay and slot set
        # cannot improve the additive objective or change any capacity.
        candidates = []
        for takes, slots_p in itertools.product(triples, itertools.permutations(slots)):
            route = list(zip(takes, slots_p))
            score = sum(scores[p, w, j, d] for w, j in route)
            candidates.append((score, route))
        score, route = max(candidates)
        options.append((score, p, int(DELAYS[d]), route))
        col = np.zeros(28)
        col[[p, 12 + d, *(24 + j for j in slots)]] = 1
        constraints.append(col)
    rhs = np.repeat([1, 9], [24, 4])
    feasible = LinearConstraint(np.array(constraints).T, rhs, rhs)
    fit = milp(
        [-v[0] for v in options],
        integrality=1,
        bounds=Bounds(0, 1),
        constraints=feasible,
        options={"mip_rel_gap": 0.0},
    )
    assert fit.success
    rows = [None] * 12
    ranks = [[] for _ in range(4)]
    for i in np.flatnonzero(fit.x > 0.5):
        _, p, d, route = options[i]
        rows[p] = [d, [0], [0], [0], [0]]
        for w, j in route:
            ranks[j].append((video[p, w] + d, p, w))
    for j, attacks in enumerate(ranks):
        assert len(attacks) == 9
        for k, (_, p, w) in enumerate(sorted(attacks)):
            rows[p][w + 1] = [j + 1, k + 1]
    return {"panels": rows}


def score_curves(video, t, curves):
    # Correlate each curve with a short Gaussian contact pulse.
    smooth = gaussian_filter1d(curves, 0.51 / (t[1] - t[0]), axis=1)
    scores = np.zeros((12, 4, 4, len(DELAYS)))
    for j, curve in enumerate(normalized(smooth)):
        score = np.interp(video[:, :, None] + DELAYS, t, curve, left=-2, right=-2)
        scores[:, :, j] = np.arcsinh(score)
    return scores


def peak_scores(video, peaks):
    # Give the optimizer the complete list of attacks in both modalities.
    scores = np.zeros((12, 4, 4, len(DELAYS)))
    for slot, points in enumerate(peaks):
        error = abs(video[:, :, None, None] + DELAYS[:, None] - points).min(-1)
        scores[:, :, slot] = -np.log1p((error / 0.55) ** 2)
    return scores


def templates(waveform, peaks):
    """Leave one slot out, using each other slot's earliest attack as a template."""
    from scipy.fft import irfft, next_fast_len, rfft
    from scipy.signal import resample_poly

    x = resample_poly(waveform, 1, 2, axis=1).astype(np.float32)
    x[:, 1:] -= 0.84 * x[:, :-1]
    rate = FS / 2
    width, lead = round(0.036 * rate), round(0.003 * rate)
    scale = rate / 30
    length = x.shape[1]
    nfft = next_fast_len(length + width)
    source = np.arange(length)
    banks = []
    for section, attack in zip(x, peaks[:, 0]):
        bank = []
        for speed in np.arange(0.915, 1.096, 0.005):
            ix = attack * scale + speed * (np.arange(width) - lead)
            sample = np.interp(ix, source, section)
            bank.append(sample / np.linalg.norm(sample))
        banks.append(rfft(np.float32(bank), nfft, axis=1).conj())
    curves = []
    for slot, section in enumerate(x):
        query = rfft(section, nfft)
        best = np.zeros(length - width + 1, dtype=np.float32)
        for other, bank in enumerate(banks):
            if other == slot:
                continue
            corr = irfft(query * bank, nfft, axis=1)[:, : len(best)]
            best = np.maximum(best, np.max(abs(corr), axis=0))
        sums = np.pad(np.cumsum(section.astype(float) ** 2), (1, 0))
        norm = np.sqrt(sums[width:] - sums[:-width] + width * 0.005 * np.mean(section**2))
        curves.append(maximum_filter1d(best / norm, round(scale * 0.4))[::16])
    return (16 * np.arange(len(curves[0])) + lead) / scale, np.array(curves)


def predictions(assets, video, peaks):
    x = evidence.waveform(assets)
    mag = stft(x)
    for detector in (multiscale_rms, superflux, factorization, mfcc_chroma_prediction):
        scores = score_curves(video, *detector(x, mag))
        yield detector.__name__, routing(video, scores)
    yield "cross_slot_templates", routing(video, score_curves(video, *templates(x, peaks)))
    yield "nearest_peak_milp", routing(video, peak_scores(video, peaks))


def affine_scan(x):
    """Replay both pairwise warp sweeps and the four-section seed test used on v0.1."""
    from scipy.fft import irfft, rfft

    def sweep(stride, n, steps, increment, threshold):
        raw = np.float32(x * 32768)
        if stride == 2:
            raw = gaussian_filter1d(raw, 0.85, axis=1)
        ticks = np.arange(0, raw.shape[1], stride)
        clock = np.arange(raw.shape[1])

        def spectrum(rate):
            windows = [np.interp(ticks * rate, clock, y, right=0) for y in raw]
            z = rfft(np.float32(windows), n)
            return z / np.sqrt(np.mean(abs(z) ** 2, axis=0) + 1)

        base = spectrum(1)
        highest = 0.0
        matches = []
        for k in range(steps):
            rate = 1 - k * increment
            corr = irfft(base[:, None] * spectrum(rate).conj(), workers=3)
            np.einsum("iij->ij", corr)[:] = 0.0
            peak = float(corr.max())
            highest = max(highest, peak)
            if peak <= threshold:
                continue
            u, v, p = np.where(corr > threshold)
            keep = (corr[u, v, p] >= corr[u, v, (p + 1) % n]) & (corr[u, v, p] > corr[u, v, p - 1])
            for i, j, pos in zip(u[keep], v[keep], p[keep]):
                shift = ((int(pos) + n // 2) % n - n // 2) * stride
                a = (27000 - shift) * rate - 27000
                e = float(corr[i, j, pos])
                matches.extend([(e, i, j, a, rate), (e, j, i, -a / rate, 1 / rate)])
        edges = [[[] for _ in raw] for _ in raw]
        for e, i, j, a, b in sorted(matches, reverse=True):
            if all(abs(a - c) > 500 or abs(b - d) > 0.012 for c, d, _ in edges[i][j]):
                edges[i][j].append((a, b, e))
        seeds = groups = 0
        for i, j in itertools.combinations(range(len(raw)), 2):
            for a, b, e in edges[i][j]:
                if e < 0.057:
                    continue
                seeds += 1
                supporters = 0
                for m in range(len(raw)):
                    if m in (i, j):
                        continue
                    if any(
                        abs(u - z - a * w) < 12 and abs(v - w * b) < 0.001
                        for u, v, _ in edges[i][m]
                        for z, w, _ in edges[j][m]
                    ):
                        supporters += 1
                groups += int(supporters >= 2)
        return {
            "ordered_pairs": len(x) * (len(x) - 1),
            "rate_count": steps,
            "step": increment,
            "stride": stride,
            "fft_length": n,
            "threshold": threshold,
            "highest_whitened_correlation": highest,
            "local_maxima": len(matches) // 2,
            "seeds_at_0_057": seeds,
            "supported_seeds": groups,
        }

    coarse = sweep(2, 32768, 431, 0.0002, 0.045)
    fine = sweep(1, 65536, 885, 0.0001, 0.034)
    report = {"coarse": coarse, "fine": fine}
    if not (coarse["supported_seeds"] or fine["supported_seeds"]):
        report["recovered_clusters"] = 0
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    visual = evidence.picture(args.assets)[0]
    audio = evidence.audio(args.assets)[0]
    for name, pred in predictions(args.assets, visual, audio):
        folder = args.out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "answer.json").write_text(json.dumps(pred) + "\n")
    scan = affine_scan(evidence.waveform(args.assets))
    (args.out / "affine_scan.json").write_text(json.dumps(scan, indent=2) + "\n")
