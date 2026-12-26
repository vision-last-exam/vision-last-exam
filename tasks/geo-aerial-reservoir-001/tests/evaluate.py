"""Offline, all-or-nothing name matching against the task's private alias lists."""
import argparse
import json
import unicodedata
from pathlib import Path


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def normalize(name):
    return "".join(unicodedata.normalize("NFKC", name).casefold().split())


def grade(path, aliases):
    if path.is_symlink() or not path.is_file():
        return {"reward": 0, "status": "missing or invalid file"}
    with path.open("rb") as stream:
        data = stream.read(4097)
    if len(data) > 4096:
        return {"reward": 0, "status": "oversized file"}
    obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    if (not isinstance(obj, dict) or obj.keys() != aliases.keys()
            or not all(isinstance(v, str) and v.strip() for v in obj.values())):
        return {"reward": 0, "status": "invalid answer schema"}
    matched = {
        field: normalize(obj[field]) in {normalize(value) for value in values}
        for field, values in aliases.items()
    }
    return {"reward": int(all(matched.values())), "status": "graded", "matched": matched}


def main():
    parser = argparse.ArgumentParser()
    for key in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    aliases = json.loads(args.gt.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    try:
        report = grade(args.pred, aliases)
    except (OSError, ValueError, RecursionError):
        report = {"reward": 0, "status": "unreadable file or invalid JSON"}
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
