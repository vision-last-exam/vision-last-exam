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


def valid_row(row, target):
    if type(row) is not list or len(row)!=6 or row[0]!=target[0] or any(type(a) is not int for a in row[1:]):
        return False
    _,a,z,x,y,p = row
    if not (0 <= a < 360 and 83 <= z <= 113 and 0 <= x <= 511 and 0 <= y <= 511 and 0 <= p <= 100):
        return False
    angle_error = abs((a-target[1]+180)%360-180)
    return (angle_error <= 3 and abs(z-target[2]) <= 3 and
            (x-target[3])**2+(y-target[4])**2 <= 36 and abs(p-target[5]) <= 4)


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
