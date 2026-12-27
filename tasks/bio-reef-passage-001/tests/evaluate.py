"""Offline all-events verifier. Error signs are submitted minus reference."""
from collections import Counter
import json
import os
from pathlib import Path
import stat
import sys


MAX_BYTES = 65536
FRAME_TOLERANCE = 3
DURATION_TOLERANCE = 4


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate JSON key')
    return result


def reject_number(_):
    raise ValueError('Only integer frame numbers are accepted')


def load(path, ids):
    # A FIFO must not stall the verifier, nor may a symlink redirect it.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError('Expected a regular file of at most 64 KiB')
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('Answer too large')
    obj = json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                     parse_float=reject_number, parse_constant=reject_number)
    if type(obj) is not dict or set(obj) != {'events'} or type(obj['events']) is not list:
        raise ValueError('Expected an object containing only an events array')
    rows = obj['events']
    previous = -1
    for i, row in enumerate(rows, 1):
        if type(row) is not list or len(row) != 4:
            raise ValueError(f'Row {i}: expected [ID, direction, gate, frame]')
        tag, direction, gate, frame = row
        if not all(type(v) is str for v in row[:3]) or tag not in ids:
            raise ValueError(f'Row {i}: invalid fish ID or label type')
        if direction not in ('IN', 'OUT') or gate not in ('L', 'T', 'R', 'B'):
            raise ValueError(f'Row {i}: invalid direction or gate')
        if type(frame) is not int or not 0 <= frame <= 2100:
            raise ValueError(f'Row {i}: invalid frame')
        if frame <= previous:
            raise ValueError(f'Row {i}: frames must be strictly increasing')
        previous = frame
    return rows


def index(rows):
    # Match diagnostics by fish and occurrence, so one omission doesn't shift
    # every later timing error. Global rank remains a separate mandatory test.
    counts = Counter()
    result = {}
    for rank, (tag, direction, gate, frame) in enumerate(rows, 1):
        counts[tag, direction] += 1
        result[tag, counts[tag, direction], direction] = (rank, gate, frame)
    return result


def grade(rows, gold):
    actual, expected = index(rows), index(gold)
    events, visits, errors = [], [], []
    for key, (rank, gate, frame) in expected.items():
        tag, visit, direction = key
        other_rank, side, t = actual.get(key, (None, None, None))
        delta = None if t is None else t - frame
        if delta is not None:
            errors.append(abs(delta))
        events.append(dict(id=tag, visit=visit, direction=direction, rank=rank,
                           received_rank=other_rank, order_ok=rank == other_rank,
                           gate=side, gate_ok=side == gate, frame=t, frame_error=delta,
                           time_ok=delta is not None and abs(delta) <= FRAME_TOLERANCE))
        if direction == 'OUT':
            entry = (tag, visit, 'IN')
            start = actual.get(entry, (None, None, None))[2]
            length = None if t is None or start is None else t - start
            err = None if length is None else length - (frame - expected[entry][2])
            visits.append(dict(id=tag, visit=visit, frames=length, duration_error=err,
                               duration_ok=err is not None and abs(err) <= DURATION_TOLERANCE))

    correct = sum(e['order_ok'] and e['gate_ok'] and e['time_ok'] for e in events)
    spans = sum(v['duration_ok'] for v in visits)
    passed = len(rows) == len(gold) == correct and spans == len(visits)
    return dict(reward=int(passed), error=None, events_received=len(rows),
                events_expected=len(gold), visits_expected=len(visits),
                ids_at_rank=sum(a[0] == b[0] for a, b in zip(rows, gold)),
                identities_and_directions_at_rank=sum(e['order_ok'] for e in events),
                correct_gates=sum(e['gate_ok'] for e in events),
                correct_times=sum(e['time_ok'] for e in events),
                correct_events=correct, correct_durations=spans,
                timed_events=len(errors), frame_mae=sum(errors) / len(errors) if errors else None,
                max_abs_frame_error=max(errors, default=None), events=events, visits=visits)


def main(answer, reward, report):
    gold = json.loads(Path(__file__).with_name('gt.json').read_text(encoding='utf-8'))['events']
    try:
        rows = load(answer, {r[0] for r in gold})
        result = grade(rows, gold)
    except (OSError, ValueError, OverflowError, RecursionError) as exc:
        result = {'reward': 0, 'error': str(exc)[:160]}
    report.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    reward.write_text(str(result['reward']) + '\n', encoding='ascii')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
