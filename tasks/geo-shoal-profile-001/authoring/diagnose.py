"""Audit the frozen transect. Run from any directory with Python 3, SciPy and OpenCV."""
import json
from pathlib import Path
import sys
import numpy as np

here = Path(__file__).resolve().parent
task = here.parent
sys.path.insert(0, str(task / "solution"))
import compute as model


def depths(path):
    return np.array(json.loads(path.read_text(encoding="utf-8"))["depth_m"])


def rms(values):
    return float(np.mean(values**2)**0.5)


def measure(p, g):
    e = p - g
    return dict(rms_m=rms(e), bias_m=float(e.mean()),
                within_30_cm=int((np.abs(e) <= .30).sum()),
                errors_m=e.round(5).tolist(), reward=int(rms(e) <= .30))


def speed_only(movie, separation, half_width):
    # Estimate travel time between two parallel strips, then use c^2/g.
    here = []
    for y in np.r_[10:100:10, 110:200:10]:
        a = movie[:, y-half_width:y+half_width+1].astype(float)
        a -= a.mean(0)
        l = a[:, :, 44-separation]
        r = a[:, :, 44+separation]
        c = np.array([(l[k:]*r[:len(l)-k]).mean() for k in range(10*separation+1)])
        j = int(np.argmax(c))
        if 0 < j < len(c)-1:
            j += .5 * (c[j+1] - c[j-1]) / max(1e-9, 2*c[j] - c[j-1] - c[j+1])
        here.append((10 * separation / max(.1, .5 * j))**2 / 9.81)
    return np.clip(here, 1, 8)


def stability(survey_movie):
    # Keep the full-record peak fixed. Vary only the seven overlapping
    # 128 s blocks. Adjacent blocks overlap, so this is sensitivity, not a CI.
    series = []
    for j in range(0, 769, 128):
        window = survey_movie[j:j+256]
        taper = np.hanning(256).astype("f")[:, None, None]
        series.append(np.fft.rfft((window - window.mean(0)) * taper, axis=0)[24])
    series = np.stack(series)
    omega = 2*np.pi*0.1875

    def once(select):
        q = series[select]
        gradients = []
        for axis in (1, 2):
            pairs = np.roll(q, -1, axis=axis) * np.roll(q, 1, axis=axis).conj()
            gradients.append(np.angle(model.gaussian_filter(pairs.sum(0), (5, 2.5)))/10)
        return model.profile(model.water_column(omega, *gradients))

    ix = np.arange(len(series))
    full = once(ix)
    deleted = np.stack([once(ix[ix != j]) - full for j in ix])
    return dict(delete_one_scaled_rms_m=6**0.5*rms(deleted),
                even_block_shift_m=rms(once(ix[::2])-full),
                odd_block_shift_m=rms(once(ix[1::2])-full))


def audit():
    f = model.frames(task / "environment/assets")
    g = depths(task / "tests/gt.json")
    report = {fn.stem: measure(depths(fn), g)
              for fn in (here / "prompt.json", here / "visual.json")}
    report["oracle"] = measure(model.solve(f), g)
    rows = np.r_[10:100:10, 110:200:10]
    report["best_constant_rms_m"] = float(g.std())
    report["best_linear_profile_rms_m"] = rms(g - np.polyval(np.polyfit(rows, g, 1), rows))
    static = {}
    for name, z in (("mean", f.mean(0)), ("std", f.std(0)), ("max", f.max(0))):
        proxy = model.profile(z)
        # Optimistic shortcut bounds even if the slope and intercept are
        # chosen in hindsight using all the survey values.
        static[name] = rms(g - np.polyval(np.polyfit(proxy, g, 1), proxy))
    report["oracle_affine_static_rms_m"] = static
    report["delay_rms_m"] = {f"distance={sep*10}m,width={10*w+5}m":
                              rms(speed_only(f, sep, w)-g)
                              for sep in (1, 2, 3) for w in (1, 3, 5)}
    trials = []
    for n, lag, y, x in ((256,1,5,2.5), (256,1,4,2), (256,1,6,3), (256,1,3,1.5),
                          (256,1,7,3.5), (256,1,4,3), (256,1,6,2),
                          (240,1,5,2.5), (272,1,5,2.5), (256,2,5,2.5)):
        h, a, b, c = model.frequency_field(f, n, lag, y, x)
        j = int(np.argmax(c))
        w = 2 * np.pi * h[j]
        d = model.water_column(w, a[j], b[j])
        r = model.profile(d)
        shallow = np.clip(w*w / (np.maximum(a[j]**2+b[j]**2, .0001)*9.81), 1, 8)
        trials.append(dict(samples=n, spacing_m=10*lag, sigma_px=[y,x], hz=float(h[j]),
                           rms_m=rms(r-g), shallow_rms_m=rms(model.profile(shallow)-g)))
        if len(trials)==1:
            report["spectrum"] = [dict(hz=float(u), median_coherence=float(v))
                                  for u, v in zip(h, c)]
            report["limits_used_at_nodes"] = int(np.isin(d[rows,40:49:2], (1,8)).sum())
            report["perpendicular_only_rms_m"] = rms(model.profile(
                model.water_column(w, a[j], 0))-g)
            report["incoherent_band_mean_rms_m"] = rms(model.profile(
                model.water_column(2*np.pi*h[:,None,None], a, b).mean(0))-g)
    report["sensitivity"] = trials
    report["half_movie_rms_m"] = [rms(model.solve(q) - g) for q in np.split(f, 2)]
    report["fixed_peak"] = stability(f)
    return report


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
