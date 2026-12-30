import json
import os
from pathlib import Path


def reject(_):
    raise ValueError('Invalid type')


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Repeated key')
    return dict(pairs)


def read_answer(path):
    obj = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique,
                     parse_constant=reject, parse_float=reject)
    if type(obj) is not dict or set(obj) != {'loaded'}:
        raise ValueError('Expected one loaded field')
    a = obj['loaded']
    if (type(a) is not list or len(a) != 8 or
        not all(type(i) is int and 1 <= i <= 36 for i in a) or len(set(a)) != 8):
        raise ValueError('Expected eight distinct berth numbers')
    return set(a)


if __name__ == '__main__':
    workspace = Path(os.environ.get('VLE_WORKSPACE_DIR', '/workspace'))
    out = Path(os.environ.get('VLE_LOG_DIR', '/logs/verifier'))
    out.mkdir(parents=True, exist_ok=True)
    try:
        guess = read_answer(workspace/'answer.json')
        truth = read_answer(Path(__file__).with_name('gt.json'))
        reward = int(guess == truth)
        reason = 'correct' if reward else 'incorrect set'
    except Exception:
        reward = 0
        reason = 'missing or invalid answer'
    (out/'reward.txt').write_text(str(reward)+'\n')
    (out/'report.json').write_text(json.dumps({'reward': reward, 'reason': reason})+'\n')
