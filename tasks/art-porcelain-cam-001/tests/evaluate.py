"""The cutting tree has exactly one shortest exit path."""
import json
import sys
from pathlib import Path

def invalid(*args):
    raise ValueError('invalid')

def pairs(entries):
    obj = {}
    for key, val in entries:
        if key in obj:
            invalid()
        obj[key] = val
    return obj

def read(path):
    data = json.loads(path.read_text(encoding='utf-8'), parse_constant=invalid,
                      parse_int=invalid, parse_float=invalid, object_pairs_hook=pairs)
    if type(data) is not dict or set(data) != {'moves'}:
        invalid()
    moves = data['moves']
    if type(moves) is not str or not moves or set(moves)-set('UDLR'):
        invalid()
    return moves

if __name__ == '__main__':
    target = read(Path(__file__).with_name('gt.json'))
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=True, parents=True)
    try:
        ok = read(Path(sys.argv[1]) / 'answer.json') == target
    except Exception:
        ok = False
    (out / 'reward.txt').write_text(str(int(ok))+'\n')
    (out / 'report.json').write_text(json.dumps({'reward': int(ok)})+'\n')
