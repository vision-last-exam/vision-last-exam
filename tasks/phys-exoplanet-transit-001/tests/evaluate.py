"""Deterministic offline grader for calibrated transit photometry."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key != key.strip() or key in result:
            raise ValueError('Duplicate or whitespace-padded key')
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError('Non-finite number')


def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError('Missing or oversized file')
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object,
                      parse_int=int, parse_float=Decimal, parse_constant=invalid_constant)


def within(value, target, tol):
    # Decimal limits are inclusive even at exact JSON decimal endpoints.
    return (type(value) in (int, Decimal) and Decimal(value).is_finite()
            and target - tol <= value <= target + tol)


def grade(pred, gt):
    target, tol = gt['target'], gt['tolerance']
    checks = {}

    def compare(obj, expected, path):
        if not isinstance(obj, dict) or obj.keys() != expected.keys():
            raise ValueError('Invalid answer schema')
        for key, truth in expected.items():
            name = path + key
            value = obj[key]
            if isinstance(truth, dict):
                compare(value, truth, name + '.')
            elif isinstance(truth, str):
                checks[name] = type(value) is str and value == truth
            else:
                limit = tol['deblended_mag_diff' if path == 'deblended_mag_diff.' else key]
                checks[name] = within(value, truth, limit)

    compare(pred, target, '')
    return {'reward': int(all(checks.values())), 'checks': checks}


def main():
    parser = argparse.ArgumentParser()
    for name in ('gt', 'pred', 'reward', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    gt = load(args.gt)
    try:
        report = grade(load(args.pred), gt)
    except (OSError, ValueError, RecursionError, InvalidOperation, OverflowError):
        report = {'reward': 0, 'error': 'Missing or invalid answer'}
    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    args.reward.write_text(str(report['reward']) + '\n', encoding='ascii')


if __name__ == '__main__':
    main()
