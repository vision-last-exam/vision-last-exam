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
    return type(row) is list and len(row)==3 and type(row[1]) is int and type(row[2]) is int and row == target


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
