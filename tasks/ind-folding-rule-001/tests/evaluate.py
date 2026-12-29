"""Strict offline binary grading for the two angle channels."""

import argparse
import json
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path


def reject(_):
    raise ValueError("Nonfinite")


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate key")
    return data


def parse(text):
    return json.loads(
        text,
        parse_float=Decimal,
        parse_int=Decimal,
        parse_constant=reject,
        object_pairs_hook=unique,
    )


def number(value):
    if type(value) is not Decimal or not value.is_finite() or not -150 <= value <= 150:
        raise ValueError("Expected a signed angle")
    if not value:
        return Fraction(0)
    if value.as_tuple().exponent < -12:
        raise ValueError("Too many decimal places")
    return Fraction(value)


def grade(text, gt):
    bad = {"reward": 0, "valid_format": False}
    try:
        predictions = parse(text)
        if type(predictions) is not dict or predictions.keys() != gt.keys():
            return bad
        metrics = {}
        all_errors = []
        ok = True
        for key, expected in gt.items():
            candidate = predictions[key]
            if type(candidate) is not list or len(candidate) != len(expected):
                return bad
            if any(type(pair) is not list or len(pair) != 2 for pair in candidate):
                return bad
            metrics[key] = {}
            for index, label in enumerate(["clear", "black"]):
                errors = [
                    abs(number(got[index]) - number(ref[index]))
                    for got, ref in zip(candidate, expected)
                ]
                all_errors.extend(errors)
                mean = sum(errors) / len(errors)
                peak = max(errors)
                passed = mean <= Fraction(7, 2) and peak <= 10
                ok = ok and passed
                metrics[key][label] = {
                    "mae_deg": float(mean),
                    "max_deg": float(peak),
                    "count": len(errors),
                    "pass": passed,
                }
        return {
            "reward": int(ok),
            "valid_format": True,
            "metrics": metrics,
            "count": len(all_errors),
            "overall_mae_deg": float(sum(all_errors) / len(all_errors)),
            "overall_max_deg": float(max(all_errors)),
        }
    except (ValueError, OverflowError, RecursionError, InvalidOperation):
        return bad


def main():
    ap = argparse.ArgumentParser()
    for param in ("gt", "pred", "report", "reward"):
        ap.add_argument("--" + param, type=Path, required=True)
    args = ap.parse_args()
    truth = parse(args.gt.read_text(encoding="utf-8"))
    try:
        text = args.pred.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        text = ""
    result = grade(text, truth)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.reward.write_text(str(result["reward"]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
