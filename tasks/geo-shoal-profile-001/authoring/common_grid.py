"""Common frequency grid for a phase measurement at three segment lengths.

Run without arguments for an image-only estimate. Provide the source directory
to compare it with the survey and the rest of the same video.
"""
import json
from pathlib import Path
import sys
import numpy as np
from scipy import fft
from scipy.ndimage import gaussian_filter

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK/'solution'))
from compute import frames, water_column, profile

LENGTHS = (240, 256, 272)


def coherence(movie, n):
    # One FFT grid for all durations. Zero padding interpolates the frequency
    # axis, without adding information to the observation.
    hz = fft.rfftfreq(1024, .5)
    band = (hz > .125) & (hz < .26)
    taper = np.hanning(n).astype('f')[:, None, None]
    total = None
    for j in range(0, len(movie)-n+1, n//2):
        b = movie[j:j+n]
        s = fft.rfft(taper * (b-b.mean(0)), n=1024, axis=0)[band].copy()
        terms = []
        for axis in (1, 2):
            z = np.roll(s, -1, axis=axis) * np.roll(s, 1, axis=axis).conj()
            terms.extend((z, abs(z)))
        if total is None:
            total = terms
        else:
            for dest, src in zip(total, terms):
                dest += src
    hy, py, hx, px = [gaussian_filter(t, (0, 5, 2.5)) for t in total]
    return hz[band], hy/(py+.01), hx/(px+.01)


def recover(hz, y, x):
    strength = np.median(abs(y*x)[:, 10:190, 32:70], axis=(1, 2))
    j = strength.argmax()
    water = water_column(2*np.pi*hz[j], np.angle(x[j])/10, np.angle(y[j])/10)
    return float(hz[j]), water


def measure(movie):
    results = [coherence(movie, n) for n in LENGTHS]
    estimates = {str(n):recover(*r) for n, r in zip(LENGTHS, results)}
    # Each duration casts one complex vote at each frequency and location.
    estimates['joint'] = recover(results[0][0], np.mean([r[1] for r in results], 0),
                                  np.mean([r[2] for r in results], 0))
    return estimates


def compare(estimates, survey):
    scored = np.r_[2:20:2,22:40:2]
    interleaved = np.arange(1, 40, 2)
    out = {}
    for name,(f,water) in estimates.items():
        def score(ii, station=300):
            k = (station-80)//10
            truth = survey[ii, k-2:k+3].mean(1)
            pred = water[5*ii, 2*k-4:2*k+5:2].mean(1)
            diff = pred-truth
            return {'n':len(ii), 'rms_m':round(float(np.mean(diff**2)**.5),6),
                    'bias_m':round(float(diff.mean()),6)}
        out[name] = dict(assessed=score(scored), between=score(interleaved),
                         inshore=score(scored,250), offshore=score(scored,350))
        if f is not None:
            out[name]['hz'] = f
    return out


def validate(source):
    from rebuild import verify
    video = verify(source, 'Video_Duck.mat', 'c3a1ca8f653cfb25dbde68e0354b9fae')
    images = np.rint(video['TimeStack'].transpose(2,0,1).astype('f'))
    assert np.array_equal(images[:1024], frames(TASK/'environment/assets'))
    records = [(j, j+1024) for j in range(0, 1025, 128)] + [(0,2048)]
    fields = {f'{a}:{b}':measure(images[a:b]) for a,b in records}
    survey = verify(source, 'GroundTruth_Duck.mat', '59fae42690cd43070b5760236d18e948')
    return {tag:compare(item,.077-survey['zi']) for tag,item in fields.items()}


if __name__=='__main__':
    if len(sys.argv) == 1:
        img = frames(TASK/'environment/assets')
        print(json.dumps(dict(depth_m=profile(measure(img)['joint'][1]).tolist())))
    else:
        print(json.dumps(validate(Path(sys.argv[1])), indent=2))
