"""Offline, all-or-nothing verifier for the four-season turnout register."""

import argparse
from decimal import Decimal
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import stat
import statistics


ROLES = ("LL", "LR", "RL", "RR")
GROUP_SIZES = [2] * 6 + [3] * 7 + [4] * 4
FAR = {f"F{i:02}.png" for i in range(1, 50)}
NEAR = {f"N{i:02}.png" for i in range(1, 50)}


class InvalidAnswer(ValueError):
    """A diagnostic that can safely be included in the report."""


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key != key.strip() or key in obj:
            raise InvalidAnswer("Duplicate or whitespace-padded key.")
        obj[key] = value
    return obj


def number(token):
    # Convert decimal notation without first rounding to a binary float.
    value = Decimal(token)
    if not value.is_finite():
        raise InvalidAnswer("Coordinates must be finite.")
    if not value:
        return Fraction(0)
    # No point this far from the image can satisfy the frozen tolerances.
    # Bound extreme exponents before constructing powers of ten.
    if not 0 <= value <= 528 or value.adjusted() < -1000:
        raise InvalidAnswer("Coordinate outside the usable range.")
    return Fraction(value)


def open_input(path, flags):
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    return os.open(path, flags)


def read_register(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise InvalidAnswer("Expected a regular file.")
    with open(path, encoding="utf-8", opener=open_input) as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise InvalidAnswer("Expected a regular file.")
        groups = json.load(
            stream,
            object_pairs_hook=unique_keys,
            parse_int=number,
            parse_float=number,
            parse_constant=number,
        )
    if type(groups) is not list or len(groups) != 17:
        raise InvalidAnswer("Expected an array of 17 turnouts.")

    observations, near_names, sizes = {}, set(), []
    for group in groups:
        if type(group) is not dict or set(group) != {"open_side", "surveys"}:
            raise InvalidAnswer("Each turnout must contain only open_side and surveys.")
        side, surveys = group["open_side"], group["surveys"]
        if side not in ("left", "right"):
            raise InvalidAnswer("Invalid open_side.")
        if type(surveys) is not dict or not 2 <= len(surveys) <= 4:
            raise InvalidAnswer("Expected two to four surveys per turnout.")
        members = frozenset(surveys)
        sizes.append(len(members))
        for name, item in surveys.items():
            if name not in FAR or name in observations:
                raise InvalidAnswer("Unknown or repeated far panel.")
            if type(item) is not dict or set(item) != {
                "near",
                "flip",
                "crossing",
                "rails",
            }:
                raise InvalidAnswer(f"Invalid survey fields in {name}.")
            near = item["near"]
            if type(near) is not str or near not in NEAR or near in near_names:
                raise InvalidAnswer(f"Unknown or repeated near panel in {name}.")
            near_names.add(near)
            if type(item["flip"]) is not bool:
                raise InvalidAnswer(f"Expected a boolean flip in {name}.")
            xy, rows = item["crossing"], item["rails"]
            if (
                type(xy) is not list
                or len(xy) != 2
                or any(type(x) is not Fraction for x in xy)
            ):
                raise InvalidAnswer(f"Invalid crossing in {name}.")
            if type(rows) is not list or len(rows) not in (1, 2):
                raise InvalidAnswer(f"Invalid survey row count in {name}.")
            for row in rows:
                if (
                    type(row) is not list
                    or len(row) != 4
                    or any(type(x) is not Fraction for x in row)
                ):
                    raise InvalidAnswer(
                        f"Expected four numeric rail positions per row in {name}."
                    )
            observations[name] = dict(item, members=members, side=side)
    if observations.keys() != FAR or near_names != NEAR or sorted(sizes) != GROUP_SIZES:
        raise InvalidAnswer("Incomplete panel coverage or incorrect group sizes.")
    return observations


def compare(gt, pred):
    # Keep all comparisons exact. Floating-point approximations are for display only.
    paired = oriented = crossings = 0
    squared_errors, rail_errors, wrong_rails, wrong_photos = [], [], [], []
    sites, matching, matching_sides, incomplete = set(), set(), set(), set()
    for name in sorted(gt):
        ref, ans = gt[name], pred[name]
        if len(ref["rails"]) != len(ans["rails"]):
            raise InvalidAnswer(f"Wrong number of survey rows in {name}.")
        site = ref["members"]
        sites.add(site)
        if ans["members"] == site:
            matching.add(site)
            if ans["side"] == ref["side"]:
                matching_sides.add(site)
        pair_ok = ans["near"] == ref["near"]
        orientation_ok = pair_ok and ans["flip"] == ref["flip"]
        paired += pair_ok
        oriented += orientation_ok
        d2 = sum((a - b) ** 2 for a, b in zip(ref["crossing"], ans["crossing"]))
        squared_errors.append(d2)
        crossings += d2 <= 4**2
        good = site in matching_sides and orientation_ok and d2 <= 4**2
        for i, (expected, submitted) in enumerate(zip(ref["rails"], ans["rails"])):
            for role, x, y in zip(ROLES, expected, submitted):
                error = abs(x - y)
                rail_errors.append(error)
                if error > 8:
                    good = False
                    wrong_rails.append(
                        dict(file=name, row_index=i, rail=role, abs_error=float(error))
                    )
        if not good:
            incomplete.add(site)
            wrong_photos.append(name)
    return {
        "valid": True,
        "reward": int(not wrong_photos),
        "paired": paired,
        "pair_and_orientation": oriented,
        "groups": len(matching),
        "correct_side_in_correct_group": len(matching_sides),
        "all_correct_groups": len(sites - incomplete),
        "correct_crossings": crossings,
        "max_crossing_error": round(math.sqrt(max(squared_errors)), 5),
        "correct_rails": len(rail_errors) - len(wrong_rails),
        "rail_count": len(rail_errors),
        "median_rail_error": float(statistics.median(rail_errors)),
        "max_rail_error": float(max(rail_errors)),
        "wrong_rails": wrong_rails,
        "wrong_photos": wrong_photos,
    }


def evaluate(gt_path, pred_path):
    try:
        gt = read_register(gt_path)
    except (OSError, ValueError, ArithmeticError, RecursionError, MemoryError):
        return {"reward": 0, "valid": False, "error": "Cannot load reference."}
    try:
        return compare(gt, read_register(pred_path))
    except InvalidAnswer as exc:
        error = str(exc)
    except OSError:
        error = "Missing or unreadable answer file."
    except (ValueError, ArithmeticError, RecursionError, MemoryError):
        error = "Invalid UTF-8 JSON or numeric value."
    return {"reward": 0, "valid": False, "error": error}


def main():
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "reward", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.gt, args.pred)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(report["reward"]) + "\n", encoding="ascii")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
