#!/usr/bin/env python3
"""
Zero-pixel & naive-shortcut control suite for vle/phys-pool-boiling-power-001.
Verifies that zero-pixel guesses, instruction-example copying, calibration-midpoint
heuristics, and naive single-feature pixel shortcuts all score reward = 0.
"""
import json
import random
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "tests"))
import evaluate  # noqa: E402


def main() -> int:
    gt = json.loads((TASK_DIR / "tests" / "gt.json").read_text(encoding="utf-8"))
    ver_path = TASK_DIR / "authoring" / "asset_verification.json"
    ver = json.loads(ver_path.read_text(encoding="utf-8")) if ver_path.is_file() else None

    controls = []

    # 1. Exact instruction.md placeholder example
    controls.append(("instruction_placeholder_example", {
        "rig_a_ascending_order": ["A_TEST_01", "A_TEST_02", "A_TEST_03", "A_TEST_04"],
        "rig_b_ascending_order": ["B_TEST_01", "B_TEST_02", "B_TEST_03", "B_TEST_04"],
        "film_boiling_clip": "B_TEST_04",
        "heater_power_w": {
            "A_TEST_01": 9.5, "A_TEST_02": 15.5, "A_TEST_03": 27.5, "A_TEST_04": 39.5,
            "B_TEST_01": 45.5, "B_TEST_02": 82.5, "B_TEST_03": 175.5,
        },
    }))

    # 2. Calibration midpoint constant guess (even with oracle film clip & order)
    controls.append(("constant_cal_midpoint_with_oracle_order", {
        "rig_a_ascending_order": gt["rig_a_ascending_order"],
        "rig_b_ascending_order": gt["rig_b_ascending_order"],
        "film_boiling_clip": gt["film_boiling_clip"],
        "heater_power_w": {
            "A_TEST_01": 24.0, "A_TEST_02": 24.0, "A_TEST_03": 24.0, "A_TEST_04": 24.0,
            "B_TEST_01": 107.5, "B_TEST_03": 107.5, "B_TEST_04": 107.5,
        },
    }))

    # 3. Uniformly spaced grid inside [6, 42] and [15, 200] in clip-index order
    controls.append(("uniform_grid_clip_index_order", {
        "rig_a_ascending_order": ["A_TEST_01", "A_TEST_02", "A_TEST_03", "A_TEST_04"],
        "rig_b_ascending_order": ["B_TEST_01", "B_TEST_02", "B_TEST_03", "B_TEST_04"],
        "film_boiling_clip": "B_TEST_04",
        "heater_power_w": {
            "A_TEST_01": 13.2, "A_TEST_02": 20.4, "A_TEST_03": 27.6, "A_TEST_04": 34.8,
            "B_TEST_01": 61.25, "B_TEST_02": 107.5, "B_TEST_03": 153.75,
        },
    }))

    # 4. Oracle powers but wrong Rig A order (swap adjacent pair)
    controls.append(("oracle_powers_swapped_rig_a_order", {
        "rig_a_ascending_order": ["A_TEST_02", "A_TEST_01", "A_TEST_04", "A_TEST_03"],
        "rig_b_ascending_order": gt["rig_b_ascending_order"],
        "film_boiling_clip": gt["film_boiling_clip"],
        "heater_power_w": gt["heater_power_w"],
    }))

    # 5. Oracle powers & Rig A order but wrong film_boiling_clip
    controls.append(("oracle_powers_wrong_film_clip", {
        "rig_a_ascending_order": gt["rig_a_ascending_order"],
        "rig_b_ascending_order": ["B_TEST_03", "B_TEST_04", "B_TEST_02", "B_TEST_01"],
        "film_boiling_clip": "B_TEST_01",
        "heater_power_w": {
            "A_TEST_01": 30.0, "A_TEST_02": 12.0, "A_TEST_03": 36.0, "A_TEST_04": 24.0,
            "B_TEST_02": 150.0, "B_TEST_03": 30.0, "B_TEST_04": 60.0,
        },
    }))

    # 6. Naive pixel-baseline shortcuts from asset_verification.json
    if ver:
        for feat in ["mean_dark", "vaf", "diff_l1", "grad", "Da"]:
            fa = ver["features_rig_a"]
            fb = ver["features_rig_b"]
            ord_a = sorted(["A_TEST_01", "A_TEST_02", "A_TEST_03", "A_TEST_04"], key=lambda k: fa[k][feat])
            ord_b = sorted(["B_TEST_01", "B_TEST_02", "B_TEST_03", "B_TEST_04"], key=lambda k: fb[k][feat])
            preds = {}
            preds.update(ver["baselines"]["rig_a"][feat]["preds"])
            preds.update(ver["baselines"]["rig_b_nucleate"][feat]["preds"])
            controls.append((f"naive_feature_{feat}", {
                "rig_a_ascending_order": ord_a,
                "rig_b_ascending_order": ord_b,
                "film_boiling_clip": ord_b[-1],
                "heater_power_w": preds,
            }))

    # 7. Monte Carlo 10,000 zero-pixel random guesses
    rng = random.Random(20261231)
    mc_pass = 0
    for _ in range(10000):
        oa = ["A_TEST_01", "A_TEST_02", "A_TEST_03", "A_TEST_04"]
        ob = ["B_TEST_01", "B_TEST_02", "B_TEST_03", "B_TEST_04"]
        rng.shuffle(oa)
        rng.shuffle(ob)
        film = ob[-1]
        pw = {cid: rng.uniform(6.0, 42.0) for cid in oa}
        for cid in ob[:-1]:
            pw[cid] = rng.uniform(15.0, 200.0)
        r, _ = evaluate.evaluate(gt, {
            "rig_a_ascending_order": oa,
            "rig_b_ascending_order": ob,
            "film_boiling_clip": film,
            "heater_power_w": pw,
        })
        mc_pass += r

    passed_controls = 0
    for name, cand in controls:
        r, rep = evaluate.evaluate(gt, cand)
        print(f"Control {name:40s} -> reward={r} (errors={len(rep['errors'])})")
        passed_controls += r
    print(f"Monte Carlo zero-pixel (10,000 trials)       -> passes={mc_pass}/10000 ({mc_pass/100:.4f}%)")

    # 8. Also check principled physics solver (phys_idx + film boiling visual-motion detector)
    if ver:
        fa = ver["features_rig_a"]
        fb = ver["features_rig_b"]
        # Identify film boiling clip on Rig B: lowest diff_l1 and lowest grad among all Rig B test clips
        film_pred = min(["B_TEST_01", "B_TEST_02", "B_TEST_03", "B_TEST_04"], key=lambda k: fb[k]["diff_l1"])
        nuc_b = [k for k in ["B_TEST_01", "B_TEST_02", "B_TEST_03", "B_TEST_04"] if k != film_pred]
        ord_a = sorted(["A_TEST_01", "A_TEST_02", "A_TEST_03", "A_TEST_04"], key=lambda k: fa[k]["phys_idx"])
        ord_b = sorted(nuc_b, key=lambda k: fb[k]["phys_idx"]) + [film_pred]
        pw = {}
        pw.update(ver["baselines"]["rig_a"]["phys_idx"]["preds"])
        pw.update(ver["baselines"]["rig_b_nucleate"]["phys_idx"]["preds"])
        r_phys, rep_phys = evaluate.evaluate(gt, {
            "rig_a_ascending_order": ord_a,
            "rig_b_ascending_order": ord_b,
            "film_boiling_clip": film_pred,
            "heater_power_w": pw,
        })
        print(f"Principled Physics Solver (phys_idx)         -> reward={r_phys} MRE={rep_phys['metrics']['mre_pct']}% MaxRE={rep_phys['metrics']['max_clip_rel_err_pct']}%")
        assert r_phys == 1, f"Principled physics solver failed: {rep_phys}"

    # 9. Oracle check
    r_ora, _ = evaluate.evaluate(gt, {
        "rig_a_ascending_order": gt["rig_a_ascending_order"],
        "rig_b_ascending_order": gt["rig_b_ascending_order"],
        "film_boiling_clip": gt["film_boiling_clip"],
        "heater_power_w": gt["heater_power_w"],
    })
    print(f"Oracle GT                                    -> reward={r_ora}")
    assert passed_controls == 0 and mc_pass == 0 and r_ora == 1
    print("ALL ZERO-PIXEL & SHORTCUT CONTROLS VERIFIED (0% shortcut pass, 100% physics & oracle pass).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
