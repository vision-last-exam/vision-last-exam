"""Parameter and missing-information controls using only the released measurements."""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

TASK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TASK / "solution"), str(TASK / "tests")]
import recover
from evaluate import grade, parse

ASSETS = TASK / "environment/assets"
TAKES = json.loads((ASSETS / "takes.json").read_text())
RIG = json.loads((ASSETS / "rig.json").read_text())
GRID = {
    "nominal": {},
    "penalty_0.8": {"penalty": 0.8},
    "penalty_1.2": {"penalty": 1.2},
    "smooth_0.8": {"smooth": 0.8},
    "smooth_1.45": {"smooth": 1.45},
    "clutter_0.09": {"clutter": 0.09},
    "clutter_0.17": {"clutter": 0.17},
    "blur_0.9": {"blur": 0.9},
    "blur_1.1": {"blur": 1.1},
    "reg_x_minus_1": {"dx": -1},
    "reg_x_plus_1": {"dx": 1},
    "reg_y_minus_1": {"dy": -1},
    "reg_y_plus_1": {"dy": 1},
    "no_temporal_fit": {},
    "color_frozen": {},
    "depth_frozen": {},
    "no_color": {},
    "no_depth": {},
    "center_pose_frozen": {},
    "time_reverse_media": {},
    "separate_frame_path": {},
    "no_image": {},
    "no_clutter_rejection": {"clutter": 0},
}


def analyze(arg):
    key, labels = arg
    t = TAKES[key]
    inputs = recover.get_inputs(ASSETS, key, t)
    im, d, m = inputs
    query = np.asarray(t["query_frames"])
    out = {}
    default = recover.density(RIG, inputs)
    for name in labels:
        setting = GRID[name].copy()
        decode_opts = {k: setting.pop(k) for k in ("penalty", "smooth") if k in setting}
        states = default
        if name == "no_image":
            out[name] = np.zeros((len(query), 2)).tolist()
            continue
        if name == "no_temporal_fit":
            isolated = recover.DEG[np.argmax(default, 2)]
            pred = isolated[query[:, None] + np.arange(-2, 3)].mean(1)
            out[name] = np.round(pred, 6).tolist()
            continue
        if name == "separate_frame_path":
            pred = recover.decode(default, query)
            out[name] = np.roll(pred, 1, axis=0).round(6).tolist()
            continue
        if name in [
            "color_frozen",
            "depth_frozen",
            "no_color",
            "no_depth",
            "center_pose_frozen",
            "time_reverse_media",
        ]:
            imgs = im
            depth = d
            mat = m
            if name == "color_frozen":
                imgs = np.broadcast_to(im[0], im.shape)
            if name == "depth_frozen":
                depth = np.broadcast_to(d[0], d.shape)
            if name == "center_pose_frozen":
                mat = np.broadcast_to(m[0], m.shape)
            if name == "no_color":
                imgs = np.full_like(im, 127)
            if name == "no_depth":
                depth = np.full_like(d, 800)
            if name == "time_reverse_media":
                imgs = im[::-1]
                depth = d[::-1]
            states = recover.density(RIG, (imgs, depth, mat))
        elif setting:
            states = recover.density(RIG, inputs, **setting)
        out[name] = recover.decode(states, query, **decode_opts).round(6).tolist()
    print(key, "finished", file=sys.stderr, flush=True)
    return key, out


def run():
    p = argparse.ArgumentParser()
    p.add_argument("--workers", type=int, default=2)
    args = p.parse_args()
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        rows = dict(ex.map(analyze, [(k, list(GRID)) for k in TAKES]))
    gt = parse((TASK / "tests" / "gt.json").read_text())
    report = {}
    for label in GRID:
        pred = {k: v[label] for k, v in rows.items()}
        result = grade(json.dumps(pred), gt)
        assert result["valid_format"]
        m = result.pop("metrics")
        result["signals_passing"] = sum(
            int(y["pass"]) for v in m.values() for y in v.values()
        )
        result["worst_signal_mae"] = max(
            y["mae_deg"] for v in m.values() for y in v.values()
        )
        result["errors_over_10deg"] = sum(
            abs(x - y) > 10
            for k in pred
            for row, row2 in zip(pred[k], gt[k])
            for x, y in zip(row, map(float, row2))
        )
        if label == "nominal":
            result["metrics"] = m
        report[label] = result
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
