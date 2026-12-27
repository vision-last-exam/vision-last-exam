#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os
from pathlib import Path
import cv2
import numpy as np

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))


def extract_swir_physics(mp4_path: Path) -> dict[str, float]:
    cap = cv2.VideoCapture(str(mp4_path))
    frames = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    arr = np.stack(frames, axis=0)
    H, W = arr.shape[1], arr.shape[2]
    med = np.median(arr, axis=0)

    p999 = float(np.percentile(arr, 99.9))
    n_hi = float((arr > 162.0).mean(axis=0).sum())
    n_lo = float((arr > 60.0).mean(axis=0).sum())

    hy, hx = np.where(med > max(90.0, 0.78 * float(med.max())))
    hcx, hcy = float(hx.mean()), float(hy.mean())
    y1, y2 = max(0, int(hcy - 200)), max(1, int(hcy - 90))
    x1, x2 = max(0, int(hcx - 80)), min(W, int(hcx + 80))
    up_px = float((med[y1:y2, x1:x2] > 60.0).sum())

    dt = float(np.abs(np.diff(arr, axis=0))[:, med > 65.0].mean())
    return {"p999": p999, "n_hi": n_hi, "n_lo": n_lo, "up_px": up_px, "dt": dt}


# Calibrate physical thresholds purely from the 6 labeled reference clips in /workspace/reference/
refs = {p.stem: extract_swir_physics(p) for p in sorted((WS / "reference").glob("*.mp4"))}

sat_thr = 0.5 * (refs["spot_overheating"]["p999"] + refs["stable_deposition"]["p999"])
stable_hi_thr = 0.5 * refs["stable_deposition"]["n_hi"]
wide_pool_thr = 0.35 * min(refs["wire_misalignment"]["n_lo"], refs["low_power_high_spot"]["n_lo"]) + 0.65 * max(refs["lateral_collision"]["n_lo"], refs["lack_of_fusion"]["n_lo"])
upper_plume_thr = 0.5 * (refs["low_power_high_spot"]["up_px"] + refs["wire_misalignment"]["up_px"])
dt_instab_thr = 0.5 * (refs["lateral_collision"]["dt"] + refs["lack_of_fusion"]["dt"])

preds = {}
for mp4 in sorted((WS / "clips").glob("run_*.mp4")):
    f = extract_swir_physics(mp4)
    if f["p999"] >= sat_thr:
        lbl = "spot_overheating"
    elif f["n_hi"] >= stable_hi_thr:
        lbl = "stable_deposition"
    elif f["n_lo"] >= wide_pool_thr:
        lbl = "low_power_high_spot" if f["up_px"] >= upper_plume_thr else "wire_misalignment"
    else:
        lbl = "lateral_collision" if f["dt"] <= dt_instab_thr else "lack_of_fusion"
    preds[mp4.stem] = lbl

(WS / "answer.json").write_text(json.dumps({"clips": preds}, indent=2) + "\n", encoding="utf-8")
PY
