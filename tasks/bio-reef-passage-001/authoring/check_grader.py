"""Exercise the installed verifier wrapper on positive boundaries and bad submissions."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


TESTS = Path(__file__).resolve().parents[1] / 'tests'
GOLD = json.loads((TESTS / 'gt.json').read_bytes())['events']


def encode(rows):
    return json.dumps({'events': rows}).encode()


def shifted(entry, exit_):
    rows = deepcopy(GOLD)
    rows[0][3] += entry
    rows[1][3] += exit_
    return encode(rows)


def cases():
    good = encode(GOLD)
    yield 'exact', good, 1
    yield 'early-limit', shifted(-3, 0), 1
    yield 'late-limit', shifted(0, 3), 1
    yield 'length-limit', shifted(-2, 2), 1
    yield 'time-exceeded', shifted(4, 4), 0
    yield 'length-exceeded', shifted(-3, 2), 0
    for col, change in enumerate(('A', 'OUT', 'R', 2101)):
        rows = deepcopy(GOLD)
        rows[0][col] = change
        yield f'wrong-column-{col}', encode(rows), 0
    swapped = deepcopy(GOLD)
    for row in swapped:
        row[0] = {'D': 'M', 'M': 'D'}.get(row[0], row[0])
    yield 'identity-switch', encode(swapped), 0
    yield 'missing-return', encode(GOLD[:20] + GOLD[22:]), 0
    yield 'extra-visit', encode(GOLD + [['H', 'IN', 'R', 2060], ['H', 'OUT', 'B', 2080]]), 0
    yield 'reversed', encode(GOLD[::-1]), 0
    yield 'repeated-event', encode([GOLD[0]] + GOLD), 0
    yield 'wrong-arity', encode([GOLD[0] + ['x']] + GOLD[1:]), 0
    yield 'extra-key', good[:-1] + b',"extra":1}', 0
    yield 'duplicate', good[:-1] + b',' + good[1:], 0
    yield 'escaped-duplicate', b'{"\\u0065vents":[],' + good[1:], 0
    yield 'trailing-object', good + b'{}', 0
    yield 'invalid-utf8', good + b'\xff', 0
    yield 'too-large', good + b' ' * 65536, 0
    yield 'deep-nesting', b'[' * 2000 + b']' * 2000, 0
    for value in ('44.0', '44e0', 'true', 'null', '"44"', 'NaN', 'Infinity', '-1'):
        yield 'frame-' + value, good.replace(b'44]', value.encode() + b']', 1), 0
    for name in ('missing', 'symlink', 'directory', 'fifo'):
        yield name, None, 0
    for name, raw in [('empty', b''), ('broken', good[:-1]), ('empty-list', encode([])),
                      ('array', b'[]'), ('null', b'null')]:
        yield name, raw, 0


def check(scratch):
    totals = [0, 0]
    for name, raw, want in cases():
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            work = Path(tmp)
            log, answer = work / 'log', work / 'answer.json'
            if raw is not None:
                answer.write_bytes(raw)
            elif name == 'symlink':
                answer.symlink_to(TESTS / 'gt.json')
            elif name == 'directory':
                answer.mkdir()
            elif name == 'fifo':
                os.mkfifo(answer)
            env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(log),
                       VLE_PYTHON=sys.executable)
            subprocess.run(['bash', str(TESTS / 'test.sh')], env=env, check=True, timeout=10)
            result = json.loads((log / 'report.json').read_text())
            assert (log / 'reward.txt').read_text() == f'{want}\n' and result['reward'] == want, name
            if name == 'length-exceeded':
                assert result['correct_times'] == len(GOLD) and result['correct_durations'] == len(GOLD)//2 - 1
            totals[want] += 1
    print('Verified wrapper controls:', totals[1], 'accepted,', totals[0], 'rejected')


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())
