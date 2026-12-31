"""Offline binary scoring for the three shredded records."""
import argparse
import json
import re
import stat
import string
from pathlib import Path

MAX_BYTES = 16_384
FOLD = str.maketrans(string.ascii_uppercase + "“”", string.ascii_lowercase + '""')


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def read_prediction(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
        raise ValueError("expected a bounded regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversized submission")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)


def normalize(value):
    if not isinstance(value, str) or not value.strip():
        return None
    return " ".join(value.translate(FOLD).split())


def collaborator(value):
    name = normalize(value)
    if name and re.fullmatch(r"[a-z]+ [a-z]\.", name):
        return name[:-1]
    return name


def same_items(values, expected, canonicalize=normalize):
    if not isinstance(values, list) or len(values) != len(expected):
        return False
    items = {canonicalize(item) for item in values}
    return len(items) == len(values) and items == set(map(canonicalize, expected))


def evaluate(path, gt):
    result = dict.fromkeys(gt, False)
    try:
        answer = read_prediction(path)
    except (OSError, ValueError, RecursionError):
        return {"reward": 0, "questions": result, "error": "missing or invalid answer file"}
    if not isinstance(answer, dict) or answer.keys() != gt.keys():
        return {"reward": 0, "questions": result, "error": "wrong top-level schema"}
    result["collaborators"] = same_items(answer["collaborators"], gt["collaborators"], collaborator)
    note = answer["note"]
    result["note"] = (
        isinstance(note, dict)
        and note.keys() == gt["note"].keys()
        and all(normalize(note[k]) == normalize(v) for k, v in gt["note"].items())
    )
    result["fragments"] = same_items(answer["fragments"], gt["fragments"])
    return {"reward": int(all(result.values())), "questions": result}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    report = evaluate(args.pred, gt)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
