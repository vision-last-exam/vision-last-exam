#!/usr/bin/env python3
"""Strict verifier for geo-beam-eigenmodes-001 (Harbor 1.4 §4.3 compliant)."""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

MAX_SUBMISSION_BYTES = 1 * 1024 * 1024


def fail(msg: str) -> dict:
    return {"reward": 0, "valid": False, "error": msg}


def strict_json_loads(raw: str) -> object:
    def reject_const(val: str) -> None:
        raise ValueError(f"Non-standard JSON constant: {val}")

    def check_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        seen_norm: set[str] = set()
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            kn = k.strip()
            if kn in seen_norm:
                raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
            seen_norm.add(kn)
            out[k] = v
        return out

    return json.loads(raw, parse_constant=reject_const, object_pairs_hook=check_pairs)


def is_finite_num(v: object) -> bool:
    if type(v) not in (int, float):
        return False
    try:
        return math.isfinite(v)
    except OverflowError:
        return False


def evaluate(sub_path: Path, gt_path: Path) -> dict:
    if sub_path.is_symlink():
        return fail("Submission file must not be a symlink")
    if not sub_path.is_file():
        return fail(f"Submission file not found: {sub_path}")
    if sub_path.stat().st_size > MAX_SUBMISSION_BYTES:
        return fail("Submission file exceeds 1 MiB limit")

    try:
        sub = strict_json_loads(sub_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return fail(f"Invalid JSON: {exc}")

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    freq_tol = float(gt["freq_tol_hz"])
    node_tol = float(gt["node_tol_px"])
    mac_min = float(gt["mac_min"])
    n_stations = len(gt["y_stations"])
    gt_modes: dict = gt["modes"]

    if not isinstance(sub, dict) or set(sub.keys()) != {"modes"}:
        return fail("Top-level JSON must be an object with sole key 'modes'")
    sub_modes = sub["modes"]
    if not isinstance(sub_modes, dict) or set(sub_modes.keys()) != set(gt_modes.keys()):
        return fail("Key 'modes' must map exact keys mode_1..mode_4")

    modes_passed = 0
    min_mac = 1.0
    max_df = 0.0
    max_dn = 0.0
    per_mode = {}

    for mname in sorted(gt_modes.keys()):
        gm = gt_modes[mname]
        sm = sub_modes[mname]
        if not isinstance(sm, dict) or set(sm.keys()) != {"freq_hz", "nodes_y", "mode_shape"}:
            return fail(f"{mname}: must contain exact keys 'freq_hz', 'nodes_y', 'mode_shape'")

        if not is_finite_num(sm["freq_hz"]):
            return fail(f"{mname}: invalid 'freq_hz'")
        f_pred = float(sm["freq_hz"])
        if not (20.0 <= f_pred <= 1200.0):
            return fail(f"{mname}: freq_hz={f_pred} out of valid range [20, 1200]")

        ny = sm["nodes_y"]
        exp_n = int(gm["num_nodes"])
        if not isinstance(ny, list) or len(ny) != exp_n or not all(is_finite_num(x) for x in ny):
            return fail(f"{mname}: 'nodes_y' must be a list of exact {exp_n} finite numbers")
        ny_f = [float(x) for x in ny]
        if any(not (40.0 <= x <= 860.0) for x in ny_f):
            return fail(f"{mname}: 'nodes_y' values must lie within [40, 860]")
        if any(ny_f[i] >= ny_f[i + 1] for i in range(len(ny_f) - 1)):
            return fail(f"{mname}: 'nodes_y' must be strictly increasing")

        ms = sm["mode_shape"]
        if not isinstance(ms, list) or len(ms) != n_stations or not all(is_finite_num(x) for x in ms):
            return fail(f"{mname}: 'mode_shape' must be a list of exact {n_stations} finite numbers")
        vp = [float(x) for x in ms]
        vg = [float(x) for x in gm["mode_shape"]]
        # Normalize before squaring: the MAC is invariant to any nonzero scale.
        scale = max(map(abs, vp))
        if scale == 0:
            return fail(f"{mname}: 'mode_shape' must have non-zero norm")
        vp = [x / scale for x in vp]
        np2 = math.fsum(x * x for x in vp)
        ng2 = math.fsum(x * x for x in vg)
        dot = math.fsum(a * b for a, b in zip(vp, vg))
        mac = (dot * dot) / (np2 * ng2)

        df = abs(f_pred - float(gm["freq_hz"]))
        dn = max(abs(a - b) for a, b in zip(ny_f, gm["nodes_y"]))
        ok = (df <= freq_tol) and (dn <= node_tol) and (mac >= mac_min)
        if ok:
            modes_passed += 1
        min_mac = min(min_mac, mac)
        max_df = max(max_df, df)
        max_dn = max(max_dn, dn)
        per_mode[mname] = {
            "pass": ok,
            "freq_err_hz": round(df, 3),
            "max_node_err_px": round(dn, 2),
            "mac": round(mac, 4),
        }

    return {
        "reward": 1 if modes_passed == len(gt_modes) else 0,
        "valid": True,
        "modes_passed": modes_passed,
        "modes_total": len(gt_modes),
        "min_mac": round(min_mac, 4),
        "max_freq_err_hz": round(max_df, 3),
        "max_node_err_px": round(max_dn, 2),
        "per_mode": per_mode,
    }


def main() -> None:
    gt_path = Path(__file__).resolve().parent / "gt.json"
    if len(sys.argv) == 4:
        sub_path, rew_path, rep_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
        rep = evaluate(sub_path, gt_path)
        rew_path.parent.mkdir(parents=True, exist_ok=True)
        rew_path.write_text(f"{rep['reward']}\n", encoding="utf-8")
        rep_path.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rep))
        return
    if len(sys.argv) == 3:
        print(json.dumps(evaluate(Path(sys.argv[1]), Path(sys.argv[2]))))
        return
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", os.environ.get("WORKSPACE_DIR", "/workspace")))
    rep = evaluate(ws / "answer.json", gt_path)
    logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "reward.txt").write_text(f"{rep['reward']}\n", encoding="utf-8")
    (logs / "report.json").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
