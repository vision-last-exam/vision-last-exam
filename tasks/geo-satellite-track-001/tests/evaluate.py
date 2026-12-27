"""Offline exact-boundary grading for satellite tracks."""
import json
import os
import stat
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

LIMIT = 65536


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if not key or key.strip() != key or key in obj:
            raise ValueError('invalid or repeated key')
        obj[key] = value
    return obj


def number(token):
    d = Decimal(token)
    if not d.is_finite() or abs(d.as_tuple().exponent) > 1000 or len(d.as_tuple().digits) > 100:
        raise ValueError('invalid number')
    return Fraction(d)


def load(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= LIMIT:
            raise ValueError('invalid file')
        data = f.read(LIMIT + 1)
    if len(data) != info.st_size:
        raise ValueError('invalid length')
    return json.loads(data.decode('utf-8'), object_pairs_hook=unique,
                      parse_int=number, parse_float=number, parse_constant=number)


def check_shape(pred, ref, path=''):
    if type(pred) is not type(ref):
        raise ValueError('wrong type')
    if isinstance(ref, dict):
        if pred.keys() != ref.keys():
            raise ValueError('wrong keys')
        for k in ref:
            sub = f'{path}.{k}' if path else k
            check_shape(pred[k], ref[k], sub)
    elif isinstance(ref, list):
        if path.startswith('fastest_first_by_region.'):
            if not all(isinstance(x, str) for x in pred) or len(set(pred)) != len(pred):
                raise ValueError('invalid ranking list')
            return
        if len(pred) != len(ref):
            raise ValueError('wrong length')
        for a, b in zip(pred, ref):
            check_shape(a, b, path)


def grade(pred, ref):
    check_shape(pred, ref)
    failed = []
    for region, ranking in ref['fastest_first_by_region'].items():
        if pred['fastest_first_by_region'][region] != ranking:
            failed.append(f'fastest_first_by_region.{region}')
    for seq, gt_clip in ref['clips'].items():
        clip = pred['clips'][seq]
        for key in ('region_id', 'mirrored'):
            if clip[key] != gt_clip[key]:
                failed.append(f'clips.{seq}.{key}')
        if clip['closest'] != sorted(gt_clip['closest']):
            failed.append(f'clips.{seq}.closest')
        for label, gt in gt_clip['tracks'].items():
            track = clip['tracks'][label]
            prefix = f'clips.{seq}.tracks.{label}'
            for i, (p, q) in enumerate(zip(track['xy'], gt['xy'])):
                if sum((x-y)**2 for x, y in zip(p, q)) > Fraction(25, 4):
                    failed.append(f'{prefix}.xy[{i}]')
            for key, tol in [('path_m', 4), ('net_m', Fraction(5, 2))]:
                if track[key] < 0 or abs(track[key]-gt[key]) > tol:
                    failed.append(f'{prefix}.{key}')
            h = track['heading_deg']
            delta = abs(h-gt['heading_deg'])
            if not 0 <= h < 360 or min(delta, 360-delta) > 5:
                failed.append(f'{prefix}.heading_deg')
    return failed


if __name__ == '__main__':
    truth, answer, reward, report = sys.argv[1:]
    try:
        errors = grade(load(answer), load(truth))
    except Exception:
        errors = ['missing or malformed submission']
    score = int(not errors)
    Path(report).write_text(json.dumps({'reward': score, 'failed': errors}) + '\n')
    Path(reward).write_text(f'{score}\n')
    print(f'reward: {score}')
