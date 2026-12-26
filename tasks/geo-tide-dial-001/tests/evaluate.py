"""Offline binary comparison. The official answer also specifies all field types."""
import json
import stat
import sys
from pathlib import Path

MAX_BYTES=65_536

def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate name")
    return obj

def reject(value):
    raise ValueError("not an integer")

def same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            same(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            same(a,b) for a,b in zip(actual,expected))
    return actual == expected

def grade(path, gold):
    try:
        # Check the directory entry before opening it, including dangling links and FIFOs.
        entry = path.lstat()
        if not stat.S_ISREG(entry.st_mode) or entry.st_size > MAX_BYTES:
            raise ValueError("expected a regular answer file within the size limit")
        with path.open('rb') as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('too long')
        pred = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                          parse_float=reject, parse_constant=reject)
    except (OSError, ValueError, RecursionError):
        return {"reward":0,"reason":"missing or invalid JSON"}
    return {"reward":int(same(pred, gold)), "cases": {
        name: type(pred) is dict and same(pred.get(name), case)
        for name, case in gold.items()}}

if __name__ == "__main__":
    truth = json.loads(Path(__file__).with_name("gt.json").read_bytes(),
                       object_pairs_hook=unique)
    result = grade(Path(sys.argv[1]), truth)
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2)+"\n")
    Path(sys.argv[3]).write_text(str(result["reward"])+"\n")
    print(json.dumps(result))
