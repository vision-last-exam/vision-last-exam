#!/usr/bin/env python3
"""Verify seven exact interval-class profiles over four staves."""
import argparse
import json
from pathlib import Path

IDS = {f'{k:02}' for k in range(2, 9)}


def unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError('repeated key')
    return obj


def valid(answer):
    if type(answer) is not dict or answer.keys() != IDS:
        return False
    return all(type(row) is list and len(row) == 7 and
               all(type(v) is int and v >= 0 for v in row)
               for row in answer.values())


def grade(path, gt):
    report = {'reward': 0, 'valid': False, 'correct': 0, 'total': 7}
    try:
        answer = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)
    except (OSError, RecursionError, ValueError):
        report['error'] = 'missing or invalid JSON'
        return report
    if type(answer) is dict:
        def equal(k, j):
            return (type(answer.get(k)) is list and len(answer[k]) == 7 and
                    type(answer[k][j]) is int and answer[k][j] == gt[k][j])

        report['fields_correct'] = sum(equal(k, j) for k in IDS for j in range(7))
        report['fields_total'] = 49
        report['correct'] = sum(all(equal(k, j) for j in range(7)) for k in IDS)
    if not valid(answer):
        report['error'] = 'invalid page keys or count arrays'
    else:
        report.update(valid=True, reward=int(answer == gt))
    return report


def main():
    p = argparse.ArgumentParser()
    for arg in ('gt', 'pred', 'report', 'reward'):
        p.add_argument('--' + arg, required=True, type=Path)
    args = p.parse_args()
    reference = json.loads(args.gt.read_text(encoding='utf-8'), object_pairs_hook=unique)
    if not valid(reference):
        raise RuntimeError('invalid reference')
    report = grade(args.pred, reference)
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(str(report['reward']) + '\n')
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
