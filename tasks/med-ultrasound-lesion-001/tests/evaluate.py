#!/usr/bin/env python3
"""Deterministic verifier for med-ultrasound-lesion-001."""
import argparse, json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


def coordinate(value):
    # Bound exponent expansion before converting untrusted decimals to ratios.
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, str)):
        raise ValueError("invalid coordinate")
    number = Decimal(str(value))
    if not number.is_finite() or abs(number.adjusted()) > 1000 or abs(number.as_tuple().exponent) > 1000:
        raise ValueError("invalid coordinate")
    return Fraction(number)


def bbox_iou(a, b, resolution):
    width, height = resolution
    ax1, ay1, ax2, ay2 = map(coordinate, a)
    if not (0 <= ax1 < ax2 < width and 0 <= ay1 < ay2 < height):
        raise ValueError("out-of-frame or degenerate box")
    bx1, by1, bx2, by2 = map(coordinate, b)
    if bx2 <= bx1 or by2 <= by1:
        return Fraction(0)
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    union = (ax2 - ax1)*(ay2 - ay1) + (bx2 - bx1)*(by2 - by1) - inter
    return inter / union

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    ans_p = Path(args.pred)
    if not ans_p.exists():
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": "missing answer.json"}, indent=2) + "\n", encoding="utf-8")
        return
    try:
        pred = json.loads(ans_p.read_text(encoding="utf-8"), parse_float=Decimal)
        if not isinstance(pred, dict): raise ValueError("root must be object")
    except Exception as e:
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": f"parse error: {e}"}, indent=2) + "\n", encoding="utf-8")
        return

    pred_cases = pred.get("cases", {}) if isinstance(pred.get("cases"), dict) else {}
    thr = Fraction(str(gt.get("iou_threshold", 0.50)))
    correct = 0; total = 0; details = {}
    for cid, frames in gt["cases"].items():
        pc = pred_cases.get(cid, {}) if isinstance(pred_cases.get(cid), dict) else {}
        for fk, g in frames.items():
            total += 1
            key = f"{cid}:{fk}"
            pb = pc.get(fk)
            if not (isinstance(pb, list) and len(pb) == 4):
                details[key] = "missing"; continue
            try:
                iou = bbox_iou(pb, g["bbox"], gt["resolution"])
            except (ValueError, ArithmeticError):
                details[key] = "bad_bbox"; continue
            if iou >= thr:
                correct += 1; details[key] = f"OK iou={float(iou):.3f}"
            else:
                details[key] = f"MISS iou={float(iou):.3f}"
    min_c = int(gt.get("min_correct", total))
    reward = 1 if correct >= min_c else 0
    rep = {"correct": correct, "total": total, "iou_threshold": float(thr), "min_correct": min_c, "reward": reward, "details": details}
    Path(args.reward).write_text(f"{reward}\n", encoding="utf-8")
    Path(args.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main()
