"""Strict offline scoring. Keep decimal coordinates exact at the closed boundary."""
from decimal import Decimal
from fractions import Fraction
import json
import os
from pathlib import Path
import stat
import sys


def unique(pairs):
    obj = dict(pairs)
    if len({key.strip() for key, _ in pairs}) != len(pairs):
        raise ValueError('duplicate or whitespace-colliding key')
    return obj


def invalid(_):
    raise ValueError('nonfinite number')


def load_prediction(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError('regular files only')
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError('oversize')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                      parse_float=Decimal, parse_int=Decimal, parse_constant=invalid)


def point_ok(point, target):
    if type(point) is not list or len(point) != 2:
        return False
    for value in point:
        if not isinstance(value, Decimal) or not value.is_finite() or not 0 <= value <= 255:
            return False
        if abs(value.as_tuple().exponent) > 65536:
            return False
    return sum((Fraction(x)-Fraction(y))**2 for x,y in zip(point,target)) <= 18**2


def score(pred, truth):
    if not isinstance(pred, dict) or pred.keys() != truth.keys():
        raise ValueError('case set')
    counts = {'junctions': 0, 'ordered_pairs': 0, 'upper_tools': 0}
    for key, expected in truth.items():
        row = pred[key]
        if not isinstance(row, dict) or row.keys() != expected.keys():
            raise ValueError('field set')
        counts['junctions'] += point_ok(row['junction_xy'],expected['junction_xy'])
        counts['ordered_pairs'] += row['instruments'] == expected['instruments']
        counts['upper_tools'] += row['upper_instrument'] == expected['upper_instrument']
    return dict(reward=int(min(counts.values()) == len(truth)), total=len(truth), **counts)


if __name__ == '__main__':
    gt, answer, reward, report = map(Path,sys.argv[1:])
    truth = json.loads(gt.read_text(), parse_float=Decimal)
    try:
        result = score(load_prediction(answer), truth)
    except (OSError, ValueError, TypeError, ArithmeticError, RecursionError):
        result = dict(reward=0, error='missing or invalid answer')
    report.write_text(json.dumps(result,indent=2)+'\n')
    reward.write_text(str(result['reward'])+'\n')
    print(json.dumps(result))
