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


def ratio(a):
    from fractions import Fraction
    return Fraction(a[3]-a[2], a[1]-a[0])


def valid_eye(a, b):
    if type(a) is not list or len(a) != 4 or any(type(y) is not int for y in a):
        return False
    if not 0 <= a[0] <= a[2] < a[3] <= a[1] < 1344:
        return False
    return all(abs(x-y) <= tol for x,y,tol in zip(a,b,[32,46,32,40])) and abs(ratio(a)-ratio(b))*100 <= 10


def valid_row(row, target):
    if type(row) is not list or len(row) != 3 or row[0] != target[0]:
        return False
    if not all(valid_eye(row[i],target[i]) for i in (1,2)):
        return False
    delta = ratio(row[1])-ratio(row[2])
    return (delta > 0 if row[0]=='OD' else delta < 0) and abs(delta-ratio(target[1])+ratio(target[2]))*10 <= 1


def grade(obj, gt):
    if type(obj) is not dict or obj.keys() != gt.keys():
        return 0
    return int(all(valid_row(obj[k], gt[k]) for k in gt))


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
