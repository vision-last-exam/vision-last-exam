"""Grade focal cells, three ordered rings and pairwise distance record starts."""

import argparse
import json
import os
from pathlib import Path
import stat


# Each pair has one squared distance per frame, from start through start + K - 1.
# The verifier checks read this setting directly from the packaged script.
K = 3
FRAME_COUNT = 32
if type(K) is not int or not 1 <= K <= FRAME_COUNT:
    raise ValueError("K must be an integer from 1 to 32.")
MAX_START = FRAME_COUNT - K
INDEX_ERROR = f"Frame indices in starts must be integers from 0 to {MAX_START}."


class InvalidAnswer(ValueError):
    """A bounded diagnostic that never includes untrusted input."""


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key != key.strip() or key in result:
            raise InvalidAnswer("Duplicate or whitespace-padded key.")
        result[key] = value
    return result


def parse_integer(token):
    # No valid index needs more than two digits. Bound work before int().
    if len(token) > 2:
        raise InvalidAnswer(INDEX_ERROR)
    return int(token)


def reject_number(token):
    raise InvalidAnswer("Only integer numbers are allowed.")


def open_regular(path, flags):
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    return os.open(path, flags)


def check_id(value):
    if type(value) is not str or not value or value != value.strip():
        raise InvalidAnswer("Invalid cell ID.")


def canonical_ring(ring, focal):
    if type(ring) is not list:
        raise InvalidAnswer("Each ring must be an array of triples.")
    triples = []
    for triple in ring:
        if type(triple) is not list or len(triple) != 3:
            raise InvalidAnswer("Expected a [C, D, B] triple.")
        for value in triple:
            check_id(value)
        c, d, b = triple
        if focal in triple or c == d or b in (c, d):
            raise InvalidAnswer("A, C, D and B must be distinct within each triple.")
        # C and D are interchangeable. Keep B attached to its pair.
        triples.append((min(c, d), max(c, d), b))
    triples.sort()
    for left, right in zip(triples, triples[1:]):
        if left[:2] == right[:2]:
            raise InvalidAnswer("Repeated C/D pair within a ring.")
    return triples


def check_starts(starts, focal, rings):
    if type(starts) is not dict:
        raise InvalidAnswer("Expected an object for starts.")
    # A record's other ID is required only if it occurs in this answer row.
    cells = {focal}
    for ring in rings:
        for triple in ring:
            cells.update(triple)
    if starts.keys() != cells:
        raise InvalidAnswer("Keys in starts must exactly cover A and all IDs in rings.")
    for index in starts.values():
        # In Python, bool is a subclass of int and True == 1.
        if type(index) is not int or not 0 <= index <= MAX_START:
            raise InvalidAnswer(INDEX_ERROR)


def read_answer(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise InvalidAnswer("Expected a regular file.")
    with open(path, "rb", opener=open_regular) as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise InvalidAnswer("Expected a regular file.")
        raw = stream.read()
    answer = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_keys,
        parse_int=parse_integer,
        parse_float=reject_number,
        parse_constant=reject_number,
    )
    if type(answer) is not dict or not answer:
        raise InvalidAnswer("Expected a nonempty object keyed by query ID.")
    for row in answer.values():
        if type(row) is not dict or row.keys() != {"A", "rings", "starts"}:
            raise InvalidAnswer("Each query needs exactly A, rings and starts.")
        check_id(row["A"])
        rings = row["rings"]
        if type(rings) is not list or len(rings) != 3:
            raise InvalidAnswer("Expected exactly three ordered rings.")
        row["rings"] = [canonical_ring(ring, row["A"]) for ring in rings]
        check_starts(row["starts"], row["A"], row["rings"])
    return answer


def evaluate(gt_path, pred_path):
    try:
        gt = read_answer(Path(gt_path))
    except (OSError, ValueError, RecursionError):
        return {"reward": 0, "error": "Invalid reference file."}
    try:
        pred = read_answer(Path(pred_path))
    except InvalidAnswer as exc:
        return {"reward": 0, "error": str(exc)}
    except OSError:
        return {"reward": 0, "error": "Missing or unreadable answer file."}
    except (ValueError, RecursionError):
        return {"reward": 0, "error": "Invalid UTF-8 JSON."}
    if pred.keys() != gt.keys():
        return {"reward": 0, "error": "Query IDs do not match."}

    errors = {}
    for key, target in gt.items():
        row = pred[key]
        wrong = []
        if row["A"] != target["A"]:
            wrong.append("A")
        for i, (actual, expected) in enumerate(zip(row["rings"], target["rings"])):
            if actual != expected:
                wrong.append(f"rings[{i}]")
        if row["starts"] != target["starts"]:
            wrong.append("starts")
        if wrong:
            errors[key] = wrong
    return {
        "reward": int(not errors),
        "queries": len(gt),
        "correct_queries": len(gt) - len(errors),
        "mismatches": errors,
    }


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(args.gt, args.pred)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="ascii")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
