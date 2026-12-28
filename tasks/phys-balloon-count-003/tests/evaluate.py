"""Offline, binary VLE verifier. No free-form code execution or remote calls."""
import argparse
import json
import stat
import unicodedata
from pathlib import Path


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid_number(_):
    raise ValueError("non-finite number")


def parse(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(8193)
    if len(data) > 8192:
        raise ValueError("answer exceeds 8 KiB")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys,
                      parse_constant=invalid_number)


def require_keys(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"expected exactly {sorted(keys)}")


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("counts must be nonnegative integers")
    return value


def location(name):
    if not isinstance(name, str):
        raise ValueError("expected a location name")
    text = unicodedata.normalize("NFKC", name).casefold().replace("’", "'")
    words = text.strip(" .,").replace("-", " ").split()
    # Match complete noun phrases. A substring inside a negation is not evidence.
    modifiers = {"the", "a", "an", "in", "inside", "on", "at", "of", "by", "with",
                 "his", "her", "their", "person's", "performer's", "holder's",
                 "demonstrator's", "individual's", "man's", "woman's", "one", "other"}
    while words and words[0] in modifiers:
        words.pop(0)
    # Match the British term only as a complete destination.
    if words == ["bottle", "top"]:
        return "bottle cap"
    return " ".join(words)


def score(pred, gt):
    require_keys(pred, {"count", "groups"})
    total = count(pred["count"])
    groups = pred["groups"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups must be a nonempty array")
    aliases = {label: key for key, names in gt["aliases"].items() for label in names}
    submitted = {}
    for item in groups:
        require_keys(item, {"where", "count"})
        key = aliases.get(location(item["where"]))
        if key is None or key in submitted:
            raise ValueError("unrecognized or repeated location")
        n = count(item["count"])
        if n == 0:
            raise ValueError("groups must be nonempty")
        submitted[key] = n
    checks = {
        "total": total == gt["count"],
        "consistent_sum": sum(submitted.values()) == total,
        "destinations": submitted == gt["groups"],
    }
    return {"reward": int(all(checks.values())), "continuous_score": sum(checks.values()) / 3,
            "checks": checks}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    try:
        report = score(parse(args.pred), gt)
    except (OSError, ValueError, RecursionError) as exc:
        report = {"reward": 0, "continuous_score": 0.0, "error": str(exc)[:150]}
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
