#!/usr/bin/env python3
"""Deterministic verifier for ind-mvtec-defect-001."""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    gt_path = Path(args.gt)
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    masks_dir = gt_path.parent / "masks"
    ans_p = Path(args.pred)
    if not ans_p.exists():
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": "missing answer.json"}, indent=2) + "\n", encoding="utf-8")
        return
    try:
        pred = json.loads(ans_p.read_text(encoding="utf-8"))
        if not isinstance(pred, dict): raise ValueError("root must be object")
    except Exception as e:
        Path(args.reward).write_text("0\n", encoding="utf-8")
        Path(args.report).write_text(json.dumps({"reward": 0, "error": f"parse error: {e}"}, indent=2) + "\n", encoding="utf-8")
        return

    pred_items = pred.get("items", {}) if isinstance(pred.get("items"), dict) else {}
    dil = int(gt.get("dilate_px", 16))
    min_c = int(gt.get("min_correct", len(gt["items"])))
    yy, xx = np.ogrid[-dil:dil+1, -dil:dil+1]
    disk = (xx*xx + yy*yy) <= dil*dil
    correct = 0; details = {}
    for iid, g in gt["items"].items():
        p = pred_items.get(iid)
        if not isinstance(p, dict):
            details[iid] = "missing"; continue
        ps = str(p.get("status", "")).strip().lower()
        pd = str(p.get("defect_type", "")).strip().lower()
        if ps != g["status"] or pd != g["defect_type"]:
            details[iid] = f"mismatch pred=({ps},{pd}) gt=({g['status']},{g['defect_type']})"; continue
        if g["status"] == "good":
            if "point" not in p or p["point"] is not None:
                details[iid] = "expected_null_point"; continue
            correct += 1; details[iid] = "OK (good)"; continue
        pt = p.get("point")
        if not (isinstance(pt, list) and len(pt) == 2):
            details[iid] = "missing_point"; continue
        try:
            px, py = int(round(float(pt[0]))), int(round(float(pt[1])))
        except Exception:
            details[iid] = "bad_point"; continue
        mask = np.array(Image.open(masks_dir / g["mask_file"]).convert("L")) > 127
        h, w = mask.shape
        if not (0 <= px < w and 0 <= py < h):
            details[iid] = f"oob ({px},{py})"; continue
        if bool(binary_dilation(mask, structure=disk)[py, px]):
            correct += 1; details[iid] = f"OK ({px},{py})"
        else:
            details[iid] = f"outside_mask ({px},{py})"
    reward = 1 if correct >= min_c else 0
    rep = {"correct": correct, "total": len(gt["items"]), "min_correct": min_c, "reward": reward, "details": details}
    Path(args.reward).write_text(f"{reward}\n", encoding="utf-8")
    Path(args.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=2))

if __name__ == "__main__":
    main()
