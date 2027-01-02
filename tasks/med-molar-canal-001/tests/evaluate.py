"""Strict binary CBCT verifier. All distance comparisons use integer arithmetic."""
import json
from pathlib import Path
import sys


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def reject(_):
    raise ValueError("invalid number")


def squared(a, b):
    return sum((x-y)**2 for x, y in zip(a, b))


def within_upper(x, y, tol):
    # sqrt(x) <= sqrt(y) + tol
    residual = x - y - tol**2
    return residual <= 0 or residual**2 <= 4 * tol**2 * y


def valid_pair(pair, ref):
    if type(pair) is not list or len(pair) != 2:
        return False
    for p in pair:
        if type(p) is not list or len(p) != 3:
            return False
        if any(type(v) is not int or not 0 <= v < lim for v, lim in zip(p, (128, 192, 160))):
            return False
    d, best = squared(*pair), ref['d2']
    if not (within_upper(d, best, 4) and within_upper(best, d, 4)):
        return False
    t = [p for p in ref['t'] if squared(p, pair[0]) <= 25]
    c = [p for p in ref['c'] if squared(p, pair[1]) <= 25]
    return any(within_upper(squared(a, b), best, 2) for a in t for b in c)


def grade(obj, gt):
    if type(obj) is not dict or obj.keys() != gt.keys():
        return 0
    for side, row in gt.items():
        got = obj[side]
        if type(got) is not dict or got.keys() != row.keys():
            return 0
        if not all(valid_pair(got[k], ref) for k, ref in row.items()):
            return 0
    return 1


def main(workspace, log):
    log.mkdir(parents=True, exist_ok=True)
    gt = json.loads(Path(__file__).with_name('gt.json').read_text())
    try:
        obj = json.loads((workspace / 'answer.json').read_text(encoding='utf-8'),
                         object_pairs_hook=unique, parse_constant=reject, parse_float=reject)
        score = grade(obj, gt)
    except (OSError, ValueError, RecursionError, OverflowError):
        score = 0
    (log / 'reward.txt').write_text(f'{score}\n')
    (log / 'report.json').write_text(json.dumps({'reward': score}) + '\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
