"""Compare transverse motion and unsigned motion on the exact public images."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from compute import identify, read, traverse


def fft_peaks(s, height=12):
    f = np.abs(np.fft.rfft(s, n=10000))
    peaks = find_peaks(f)[0]
    peaks = peaks[peaks > height * 2]
    return (peaks[np.argsort(f[peaks])[-4:][::-1]] / 2).tolist()


def alternatives(series):
    x, y, vel = series
    speed, power, lat = traverse(*series)
    f = int(2 * 62.5)
    return dict(speed=speed,
                raw_energy_peaks_Hz=fft_peaks(np.mean(vel ** 2, axis=1)),
                abs_motion_peaks_Hz=fft_peaks(np.median(abs(vel), axis=1)),
                unsigned_lateral_peaks_Hz=fft_peaks(abs(lat)),
                signed_lateral_peaks_Hz=fft_peaks(lat),
                ratio_62_5_to_125=float(power[f] / power[f * 2]),
                signed_lateral_corr_at_lags_ms={
                    str(ms): float(lat[:-ms * 5] @ lat[ms * 5:] / (lat @ lat))
                    for ms in (4, 8, 16)})


def measure(pair):
    pred, combined = identify(pair)
    peaks = find_peaks(combined)[0]
    peaks = peaks[combined[peaks].argsort()[-6:][::-1]]
    tests = []
    for settings in [(50, 700), (100, 950), (80, 850, 10), (80, 850, 18),
                     (80, 850, 14, .5), (80, 850, 14, .7)]:
        ans, _ = identify(pair, *settings)
        tests.append(dict(settings=list(settings), answer=ans))
    return dict(reference=pred, leading_frequencies_Hz=[
                    [i / 2, combined[i] / combined.max()] for i in peaks],
                relative_strength_125_Hz=combined[250] / combined.max(),
                A=alternatives(pair[0]), B=alternatives(pair[1]), varying_settings=tests)


if __name__ == "__main__":
    assets = Path(__file__).resolve().parents[1] / "environment" / "assets"
    pair = [read(assets, n) for n in "AB"]
    print(json.dumps(measure(pair), indent=2))
