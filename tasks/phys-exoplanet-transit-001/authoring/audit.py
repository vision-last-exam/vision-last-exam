"""Exercise the public inputs and real shell verifier from the task checkout."""
from copy import deepcopy
from decimal import Decimal
import json
import os
from pathlib import Path
import random
import runpy
import subprocess
import sys
import tempfile

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'environment/assets'
ref = runpy.run_path(str(ROOT / 'authoring/reference_solver.py'))
evaluate = runpy.run_path(str(ROOT / 'tests/evaluate.py'))
series = json.loads((ASSETS / 'series.json').read_text())
t = np.array([row['t_sec'] for row in series])


def check(name, answer, expected):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        if answer is not None:
            if isinstance(answer, dict):
                answer = json.dumps(answer, allow_nan=False).encode()
            (path / 'answer.json').write_bytes(answer)
        env = dict(os.environ, VLE_LOG_DIR=tmp, VLE_WORKSPACE_DIR=tmp, VLE_PYTHON=sys.executable)
        subprocess.run(['bash', str(ROOT / 'tests/test.sh')], env=env, check=True, capture_output=True)
        report = json.loads((path / 'report.json').read_text())
        failed = [k for k, v in report.get('checks', {}).items() if not v]
        score = int((path / 'reward.txt').read_text())
        print(name, score, failed or report.get('error', ''), flush=True)
        assert score == report['reward'] == expected, (name, report)
        assert not (path / 'reward.json').exists()


def assets():
    size = sum(p.stat().st_size for p in ASSETS.iterdir())
    assert size <= 30 * 2**20
    names = {f['frame'] for f in series} | {f'plate_{c}.png' for c in 'ABCDEF'}
    assert len(names) == 359 and len(t) == 353 and np.all(np.diff(t) >= 30)
    assert {p.name for p in ASSETS.iterdir()} == names | {'series.json', 'catalog_sky.json'}
    assert all(set(row) == {'frame','t_sec','airmass'} for row in series)
    for name in names:
        raw = (ASSETS / name).read_bytes()
        pos = 8
        while pos < len(raw):
            length = int.from_bytes(raw[pos:pos+4], 'big')
            assert raw[pos+4:pos+8] in (b'IHDR', b'IDAT', b'IEND')
            pos += 12 + length
        image = cv2.imdecode(np.frombuffer(raw, np.uint8), -1)
        assert pos == len(raw) and image.dtype == np.uint16
        if name.startswith('plate_'):
            assert image.shape == (1280, 1280)
        else:
            assert image.shape == (640, 160)
    shell = (ROOT / 'solution/solve.sh').read_text()
    assert shell.split("<<'PYTHON'\n")[1] == (ROOT / 'authoring/reference_solver.py').read_text() + 'PYTHON\n'
    print('359 grayscale 16-bit PNGs, bytes including JSON:', size)


def invalid_inputs(good):
    encoded = json.dumps(good).encode()
    for label, text in [('missing', None), ('empty', b''), ('invalid UTF8', b'\xff'),
                        ('array', b'[]'), ('truncated', encoded[:-2]), ('deep', b'['*2000 + b']'*2000),
                        ('oversize', encoded + b' '*65536), ('extra', b'{"extra":0,' + encoded[1:]),
                        ('duplicate', b'{"transit":0,' + encoded[1:]),
                        ('nested duplicate', encoded.replace(b'"transit_star_id":', b'"transit_star_id":"S01","transit_star_id":')),
                        ('padded duplicate', b'{" transit ":0,' + encoded[1:]),
                        ('padded key', encoded.replace(b'"t_mid_sec"', b'" t_mid_sec"'))]:
        check(label, text, 0)
    mid = str(good['transit']['t_mid_sec']).encode()
    for value in [b'NaN', b'Infinity', b'-Infinity', b'true', b'1e9999', b'null', b'"1"', b'{}']:
        check(str(value), encoded.replace(mid, value), 0)
    for key in ('transit', 'deblended_mag_diff'):
        check(key, dict(good, **{key: []}), 0)
    # The five removed intermediate/non-core groups must not be accepted.
    for key, value in [('repointing_start_frames', ['051.png', '132.png', '232.png', '282.png', '332.png']),
                       ('plate_astrometry', {}),
                       ('window_assignments', {'segment_1': ['S01']}),
                       ('longest_dead_sec', 238.796),
                       ('differential_extinction_mag_per_airmass', -0.017805)]:
        trial = deepcopy(good)
        if key in ('longest_dead_sec', 'differential_extinction_mag_per_airmass'):
            trial['transit'][key] = value
        else:
            trial[key] = value
        check('removed field ' + key, trial, 0)
    for section, key in [('deblended_mag_diff', 'S33_minus_S07'), ('transit', 't_ingress_sec')]:
        trial = deepcopy(good)
        trial[section].pop(key)
        check('missing ' + key, trial, 0)
        trial = deepcopy(good)
        trial[section]['extra'] = 0.0
        check('extra ' + key, trial, 0)
    trial = deepcopy(good)
    trial['transit']['transit_star_id'] = 'S00'
    check('wrong host', trial, 0)
    trial = deepcopy(good)
    trial['transit']['transit_star_id'] = 37
    check('integer host', trial, 0)
    trial = deepcopy(good)
    trial['transit']['transit_star_id'] = ' s37'
    check('padded host', trial, 0)
    gt = json.loads((ROOT / 'tests/gt.json').read_text(), parse_float=Decimal, parse_int=Decimal)
    for section in ('deblended_mag_diff', 'transit'):
        for key, target in gt['target'][section].items():
            if isinstance(target, str):
                continue
            tol = gt['tolerance']['deblended_mag_diff' if section == 'deblended_mag_diff' else key]
            old = str(good[section][key]).encode()
            assert encoded.count(old) == 1
            for sign in (-1, 1):
                for extra in (Decimal(0), Decimal('1e-15')):
                    test = str(target + sign * (tol + extra)).encode()
                    check(section + key + ' ' + test.decode(), encoded.replace(old, test), int(not extra))


def circles(images, segments, ids, radii):
    # Give the aperture baseline correct calibrated frames and every identity.
    estimates = [{} for _ in radii]
    for p, _, standard in ref['PAIRS']:
        samples = []
        for seg, labels in zip(segments, ids):
            slots = {i+1: j for j, i in enumerate(labels)}
            if p in slots:
                for k in seg:
                    samples.append(ref['transit_apertures'](images[k, [slots[p], slots[standard]]], radii))
        totals = np.sum(samples, axis=0)
        for result, (primary, base) in zip(estimates, totals):
            result[f'S{p:02d}_minus_S{standard:02d}'] = -2.5*np.log10(primary/base)
    return estimates


def gaussian_deblend(stacks, ids, lengths, catalog, width=2.0):
    # Coarse analytic Gaussian template instead of the empirical PSF.
    r = np.hypot(ref['X'], ref['Y'])
    gauss = np.exp(-(r**2)/(2*width**2))
    gauss /= gauss[r < 10].sum()
    totals = np.zeros((len(ref['PAIRS']), 3))
    for stack, labels, count in zip(stacks, ids, lengths):
        _, flux = ref['templates'](stack, 9)
        slots = {k+1: j for j, k in enumerate(labels)}
        for i, (p, s, standard) in enumerate(ref['PAIRS']):
            if p not in slots:
                continue
            sep = (catalog[s-1] - catalog[p-1]) @ ref['rotation'](133.2) / .654
            f1, f2 = ref['binary_fit'](stack[slots[p]], gauss, sep, 10)
            totals[i] += count * np.array([f1, f2, flux[slots[standard]]])
    mags = -2.5 * np.log10(totals[:, 0] / totals[:, 2])
    return {f'S{p:02d}_minus_S{r_:02d}': m for (p, _, r_), m in zip(ref['PAIRS'], mags)}


def load_uncleaned(folder, rows):
    # Skip both the hot-pixel cleaning and the G flat-field division.
    images, prev = [], None
    for row in rows:
        raw = cv2.imread(str(folder / row['frame']), -1)
        tiles = raw.reshape(4, 5, 32, 5, 32).transpose(0, 1, 3, 2, 4).reshape(4, 25, 32, 32)
        repeat = tiles[3, :, 0, 0] == 0
        if repeat.any():
            tiles[1:, repeat] = prev[1:, repeat]
        prev = tiles
        light, bias, dark, response = tiles.astype(float)
        images.append(light - (3*dark - 2*bias)/8)
    return np.stack(images)


def direct_reward(obj):
    # In-process grading of many sampled answers; identical parser and grader.
    gt = evaluate['load'](ROOT / 'tests/gt.json')
    pred = json.loads(json.dumps(obj, allow_nan=False), parse_float=Decimal)
    try:
        return evaluate['grade'](pred, gt)['reward']
    except (ValueError, ArithmeticError):
        return 0


def random_guess_bound(good):
    gt = json.loads((ROOT / 'tests/gt.json').read_text(), parse_float=Decimal, parse_int=Decimal)
    ranges = {'S33_minus_S07': (0, 12), 'S17_minus_S07': (0, 12), 'S29_minus_S07': (0, 12),
              'S05_minus_S07': (0, 12)}
    time_range = (0, float(t[-1]))
    depth_range = (0, 30000)
    bound = Decimal(1) / 45
    for key in ranges:
        bound *= Decimal(2) * gt['tolerance']['deblended_mag_diff'] / (ranges[key][1] - ranges[key][0])
    for key in ('t_ingress_sec', 't_mid_sec', 't_egress_sec'):
        bound *= Decimal(2) * gt['tolerance'][key] / Decimal(time_range[1] - time_range[0])
    bound *= Decimal(2) * gt['tolerance']['transit_depth_ppm'] / Decimal(depth_range[1] - depth_range[0])
    rng = random.Random(20261231)
    hits = 0
    for _ in range(5000):
        guess = {
            'deblended_mag_diff': {k: rng.uniform(*ranges[k]) for k in ranges},
            'transit': {
                'transit_star_id': f'S{rng.randint(1, 45):02d}',
                't_ingress_sec': rng.uniform(*time_range),
                't_mid_sec': rng.uniform(*time_range),
                't_egress_sec': rng.uniform(*time_range),
                'transit_depth_ppm': rng.uniform(*depth_range),
            },
        }
        hits += direct_reward(guess)
    print('random guess analytic upper bound', float(bound), 'empirical hits / 5000:', hits)
    assert bound < 1e-12 and hits == 0
    check('all-zero baseline', {'deblended_mag_diff': {k: 0.0 for k in ranges},
                                'transit': {'transit_star_id': 'S01', 't_ingress_sec': 0.0,
                                            't_mid_sec': 0.0, 't_egress_sec': 0.0,
                                            'transit_depth_ppm': 0.0}}, 0)
    # A plausible catalogue-median/no-pixel guess with the right host still fails all numbers.
    check('no-pixel plausible guess', {'deblended_mag_diff': {k: 5.0 for k in ranges},
                                       'transit': {'transit_star_id': 'S37', 't_ingress_sec': 3000.0,
                                                   't_mid_sec': 6500.0, 't_egress_sec': 10000.0,
                                                   'transit_depth_ppm': 12000.0}}, 0)


def main():
    assets()
    good = ref['infer'](ASSETS)
    check('blind', good, 1)
    rows, catalog, times, air = ref['inputs'](ASSETS)
    images, segments = ref['load'](ASSETS, rows)
    _, ids = ref['astrometry'](ASSETS, catalog, images, segments)
    assert len(set.intersection(*map(set, ids))) >= 13
    lengths = list(map(len, segments))
    stacks = [ref['aligned'](images[s]) for s in segments]
    results = []
    for r, n in [(9, 9), (9.5, 9), (10, 9), (10.5, 9), (11, 9), (10, 5), (10, 7), (10, 11), (10, 13)]:
        values, ratios = ref['deblend'](stacks, ids, lengths, catalog, r, n)
        assert np.all((ratios >= .12) & (ratios <= .55))
        print('companions / primaries', ratios)
        results.append(list(values.values()))
        check(f'PSF r={r}, n={n}', dict(good, deblended_mag_diff=values), 1)
    print('PSF spreads', np.ptp(results, axis=0))
    assert np.ptp(results, axis=0).max() < .004
    consensus = np.median(results, axis=0)

    # Degenerate deblending baselines: all must score 0.
    radii = np.arange(5., 10.01, .25)
    for r, values in zip(radii, circles(images, segments, ids, radii)):
        bias = consensus - list(values.values())
        print('brightening', r, bias)
        assert np.min(bias) > .12
        check(f'circle {r}', dict(good, deblended_mag_diff=values), 0)
    gauss = gaussian_deblend(stacks, ids, lengths, catalog)
    print('Gaussian PSF difference', {k: float(gauss[k]-good['deblended_mag_diff'][k]) for k in gauss})
    check('Gaussian coarse PSF', dict(good, deblended_mag_diff=gauss), 0)
    single = [ref['aligned'](images[s[0]:s[0]+1]) for s in segments]
    mags_single, _ = ref['deblend'](single, ids, lengths, catalog)
    print('single-frame difference', {k: float(mags_single[k]-good['deblended_mag_diff'][k]) for k in mags_single})
    check('single-frame stack', dict(good, deblended_mag_diff=mags_single), 0)
    mags_one, _ = ref['deblend'](stacks, ids, lengths, catalog, 10, 1)
    print('single-template-star difference', {k: float(mags_one[k]-good['deblended_mag_diff'][k]) for k in mags_one})
    check('one template star', dict(good, deblended_mag_diff=mags_one), 0)
    raw_median = [np.median(images[s], axis=0) for s in segments]
    mags_unaligned, _ = ref['deblend'](raw_median, ids, lengths, catalog)
    print('unaligned stack difference', {k: float(mags_unaligned[k]-good['deblended_mag_diff'][k]) for k in mags_unaligned})
    check('unaligned median stack', dict(good, deblended_mag_diff=mags_unaligned), 0)

    # Transit reductions with plausible estimator variants must all score 1.
    radii = (6, 6.5, 7.5, 8, 9, 9.5, 10.5)
    curves, common = ref['common_flux'](images, segments, ids, radii)
    for r, f in zip(radii, curves):
        for cap in (.75, 1., 1.25, 10.):
            result = ref['transit'](times, air, f, common, cap)
            check(f'r={r}, cap={cap}', dict(good, transit=result), 1)
    uniform = np.linspace(times[0], times[-1], len(times))
    # The former 0.05 s uncovered-time check is no longer graded, so a uniform
    # cadence that keeps the trapezoid within tolerance now legitimately passes.
    check('uniform cadence', dict(good, transit=ref['transit'](uniform, air, curves[4], common)), 1)
    check('flat transit template', dict(good, transit={**good['transit'], 'transit_depth_ppm': 0.0}), 0)
    # A naive box guess with no light-curve fit also fails the timing tolerances.
    check('naive transit box', dict(good, transit={'transit_star_id': 'S37', 't_ingress_sec': 2000.0,
                                                   't_mid_sec': 6000.0, 't_egress_sec': 10000.0,
                                                   'transit_depth_ppm': 12000.0}), 0)

    # Calibration baselines: skipping the G flat and/or bad-pixel cleaning must score 0.
    uncorrected, _ = ref['load'](ASSETS, rows, correct=False)
    raw_stacks = [ref['aligned'](uncorrected[s]) for s in segments]
    mags, _ = ref['deblend'](raw_stacks, ids, lengths, catalog)
    print('no G, difference', list(mags.values()) - consensus)
    check('no G in binaries only', dict(good, deblended_mag_diff=mags), 0)
    flux, common = ref['common_flux'](uncorrected, segments, ids, [9])
    check('no G', dict(good, deblended_mag_diff=mags, transit=ref['transit'](times, air, flux[0], common)), 0)
    uncleaned = load_uncleaned(ASSETS, rows)
    dirty_stacks = [ref['aligned'](uncleaned[s]) for s in segments]
    mags_dirty, _ = ref['deblend'](dirty_stacks, ids, lengths, catalog)
    print('no cleaning, no G, difference', {k: float(mags_dirty[k]-good['deblended_mag_diff'][k]) for k in mags_dirty})
    flux, common = ref['common_flux'](uncleaned, segments, ids, [9])
    check('no cleaning or flat',
          dict(good, deblended_mag_diff=mags_dirty, transit=ref['transit'](times, air, flux[0], common)), 0)

    random_guess_bound(good)
    invalid_inputs(good)
    print('All checks passed.')


if __name__ == '__main__':
    main()
