"""Decode first, then audit fit, local separation and held-out observations."""

from pathlib import Path
import json
import sys
import numpy as np
from separation import gap
from unittest.mock import patch
import experiment
import detector
import canonical
from experiment import schedule, polarities, gates, stream

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root / "solution"))
import decode as d  # noqa: E402
import register  # noqa: E402


def indices(run):
    return np.array(
        [i * 512 + 16 * (n - 1) + k for i, site in enumerate(run) for n, k in site]
    )


def reference(gen):
    # Recreate tap and beam controls only after the blind inverse.
    shape = (d.N, d.N)
    gen.uniform(-np.pi, np.pi, shape)
    gen.uniform(78, 116, shape)
    which = gen.integers(4, size=shape)
    iy, ix = np.indices(shape)
    x, y = (ix + 0.5) / d.N - 0.5, (iy + 0.5) / d.N - 0.5
    carrier = []
    trajectory = []
    for _ in d.T:
        k, ky = gen.uniform(-21, 21, (2, 4))
        focus = gen.uniform(-3, 3, 4)
        a = gen.uniform(-np.pi, np.pi, 4)
        trajectory.append(np.stack((k, ky, focus)))
        carrier.append(
            a[which]
            + 2
            * np.pi
            * (k[which] * x + ky[which] * y + focus[which] * (x * x + y * y))
        )
    return which, np.stack(carrier), np.stack(trajectory)


def holdout(img, clock, b, c, m, k, gen, fitted):
    which, carrier, trajectory = reference(gen)
    L, W, inverse = d.eig(c, m, k)
    n = b.shape[1]
    times = d.T + clock * 1.0e-5
    # Recover the initial state up to selected tap and sign. A fixed
    # temporal offset per mode is invisible in a speckle phase.
    z = np.exp(
        (-12 + 1j * np.sqrt(L[:, None, None] - 144))
        * (times[None, :, None] + np.arange(-3, 4) * 0.000875)
    )
    both = np.stack([z.real, z.imag], axis=-1)
    X = both[:, -n:, 3]
    X = X - X.mean(axis=1, keepdims=True)
    A = X.transpose(0, 2, 1)
    coef = np.linalg.solve(A @ X, A @ (inverse @ b)[:, :, None])[:, :, 0]
    modes = W @ np.einsum("mtka,ma->mtk", both, coef).reshape(144, -1)
    u = (d.S @ modes.T.reshape(-1, 12, 12) @ d.S.T).reshape(48, 7, d.N, d.N)
    phase = img.astype(float) - 128
    y, x = np.indices(which.shape)
    candidates = []
    for tap in range(4):
        for sign in (-1, 1):
            angle = carrier + sign * u[:, 3 + which - tap, y, x]
            cos = np.cos(angle[-n:])
            sin = np.sin(angle[-n:])
            hh = (cos * cos).sum(0)
            ss = (sin * sin).sum(0)
            hs = (cos * sin).sum(0)
            q = (cos * phase[-n:]).sum(0)
            r = (sin * phase[-n:]).sum(0)
            det = hh * ss - hs * hs
            alpha = (q * ss - r * hs) / det
            beta = (r * hh - q * hs) / det
            residual = alpha * cos + beta * sin - phase[-n:]
            candidates.append((float(np.mean(residual**2)), tap, sign, alpha, beta))
    _, tap, sign, alpha, beta = min(candidates, key=lambda t: t[0])
    angle = carrier[:28] + sign * u[:28, 3 + which - tap, y, x]
    pred = alpha * np.cos(angle) + beta * np.sin(angle)
    terms = np.linalg.lstsq(d.B0.reshape(4, -1).T, fitted.reshape(n, -1).T, rcond=None)[
        0
    ][1:].T / (2 * np.pi)
    terms = (terms - terms[-1]) * sign
    truth = trajectory[-n:, :, tap] - trajectory[-1, :, tap]
    # Even an oracle choice of integer tilt leaves fractional error.
    return dict(
        held_out_rmse=float(np.sqrt(np.mean((pred - phase[:28]) ** 2))),
        selected_tap=tap,
        tilt_rmse=float(np.mean((terms[:-1, :2] - truth[:-1, :2]) ** 2) ** 0.5),
        curvature_rmse=float(np.mean((terms[:-1, 2] - truth[:-1, 2]) ** 2) ** 0.5),
        integer_floor=float(
            np.mean((np.rint(truth[:-1, :2]) - truth[:-1, :2]) ** 2) ** 0.5
        ),
    )


def audit():
    assets = root / "environment/assets"
    imgs, bank = d.read(assets)
    captures = d.scans(assets)
    fits = []
    summaries = []
    for img in imgs:
        row = {}
        fits.append(d.calibrate(img, stats=row))
        summaries.append(row)
        print("calibrated", len(fits), file=sys.stderr, flush=True)
    info = {}
    estimates = d.infer(captures, [r[:3] for r in fits], bank, stats=info)
    H = np.array(info.pop("masks"))
    # An independent global sign per exposure cancels from power.
    shutters = d.recover_shutters(captures[0])
    logged = gates(stream(7))
    raw, xy = register.estimate(captures[0])
    offset = detector.offsets(stream(9))
    order = (raw.reshape(16, -1) @ logged.reshape(16, -1).T).argmax(1)
    assert np.array_equal(raw, logged[order])
    assert np.array_equal(detector.flat(shutters), captures[0])
    info.update(
        fitted_offsets=xy.tolist(),
        registration_error=float(np.max(np.abs(np.subtract(xy, offset[order])))),
        flat_pixels=captures[0].size,
    )
    logged = detector.transmit(logged, offset)
    order = (shutters.reshape(16, -1) @ logged.reshape(16, -1).T).argmax(1)
    assert np.max(abs(shutters - logged[order])) < 1e-5 and len(set(order)) == 16
    info.update(aperture_matches=16, permutation=order.tolist())
    signs = polarities()[order]
    assert np.all(abs((H * signs).sum(1)) == 12)
    i, j = np.triu_indices(16, 1)
    bits = (signs * signs[:, 0, None] < 0) @ (1 << np.arange(11, -1, -1))
    info.update(
        direct_edge_hits=int(np.sum(info.pop("edges") == (bits[i] ^ bits[j]))),
        total_edges=len(i),
        matched_exposures=len(H),
    )
    gen = stream(5)
    results = []
    for img, maps, guess, fit, row, drive in zip(
        imgs, captures[1], estimates, fits, summaries, info.pop("trials"), strict=True
    ):
        c, m, k, delay, sensor_error, b = fit
        row.update(drive)
        # Reintegrate kicks in the original order, using the decoded
        # shutters, signs, installation and commands. No log enters here.
        with patch.object(experiment, "polarities", return_value=H):
            _, image = experiment.evolve(
                np.rint(bank * 32768).astype(np.int16),
                dict(speed=c, sites=guess),
                dict(mass=m, spring=k),
                [0],
                np.random.default_rng(1),
            )
        replay = (image * shutters).sum(0).ravel() * d.COUNTS / 1e8
        projected = canonical.image(guess, (c, m, k), bank, H, shutters)
        err = np.abs(replay - projected)
        normalized = (replay - maps.ravel()) / np.sqrt(replay / 64 + 1 / 12)
        row.update(
            replayed_pixels=maps.size,
            integrator_max_delta=float(err.max()),
            standardized_rms=float(np.mean(normalized**2) ** 0.5),
            standardized_bias=float(normalized.mean()),
        )
        assert err.max() < 0.01 and 0.90 < row["standardized_rms"] < 1.10
        ids = indices(guess)
        D, B, L = d.power_dictionary(c, m, k, bank)
        row.update(gap(D, B, L, H, ids, maps, shutters, d))
        assert (
            min(row[x] for x in ("single_ratio", "swap_ratio", "global_tick_ratio")) > 1
        )
        clock = schedule()[len(results)]
        assert row.pop("timing") == clock[-len(delay) :].tolist()
        row.update(holdout(img, clock, b, c, m, k, gen, row.pop("carrier")))
        row.update(
            timing_count=len(delay),
            prefit_correct=len(set(row.pop("prefit")) & set(ids)),
            sensor_rmse=float(sensor_error * 100),
            mass=m.tolist(),
            spring=k.tolist(),
            answer=guess,
        )
        results.append(row)
        print(
            len(results),
            row["held_out_rmse"],
            row["map_rmse"],
            file=sys.stderr,
            flush=True,
        )
    runs = json.loads((here / "drives.json").read_text())
    loads = json.loads((here / "loads.json").read_text())
    for row, run, load in zip(results, runs, loads, strict=True):
        assert row.pop("answer") == run["sites"] and row["speed"] == run["speed"]
        assert row.pop("mass") == load["mass"] and row.pop("spring") == load["spring"]
    return dict(
        timing_offsets_checked=sum(r["timing_count"] for r in results),
        switches=info,
        triggers=288,
        matched_load_grades=3456,
        matched_speeds=12,
        trials=results,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
