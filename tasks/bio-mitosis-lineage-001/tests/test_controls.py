#!/usr/bin/env python3
"""Isolated end-to-end and negative-control test suite for bio-mitosis-lineage-001."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_verifier(workspace: Path) -> tuple[int, dict, int]:
    """Run tests/test.sh against an isolated workspace and return (reward, report, returncode)."""
    with tempfile.TemporaryDirectory(prefix="vle_ver_") as log_tmp:
        log_dir = Path(log_tmp)
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(workspace)
        env["VLE_LOG_DIR"] = str(log_dir)
        env["VLE_PYTHON"] = sys.executable
        proc = subprocess.run(
            ["bash", str(TEST_SH)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"test.sh failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )
        reward_txt = (log_dir / "reward.txt").read_text(encoding="utf-8").strip()
        assert reward_txt in {"0", "1"}, f"Unexpected reward.txt: {reward_txt!r}"
        report = json.loads((log_dir / "report.json").read_text(encoding="utf-8"))
        return int(reward_txt), report, proc.returncode


def build_exact_gt_answer(gt: dict, use_tra_centroids: bool = False) -> dict:
    out = {}
    key = "gt_tra_centroid" if use_tra_centroids else "centroid"
    for sid, entry in gt["lineages"].items():
        out[sid] = {
            "divided": bool(entry["divided"]),
            "mitosis_frames": list(entry["mitosis_frames"]),
            "final_descendant_count": int(entry["final_descendant_count"]),
            "final_centroids": [list(d[key]) for d in entry["final_descendants"]],
        }
    return {"lineages": out}


def build_nn_no_mitosis_answer(workspace: Path) -> dict:
    """Real nearest-neighbor tracking across all 60 frames WITHOUT mitosis detection."""
    prev_flag = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(TASK_DIR / "solution"))
    try:
        from reference_solver import load_grayscale_frame, segment_nuclei
    finally:
        sys.dont_write_bytecode = prev_flag

    queries = json.loads((workspace / "queries.json").read_text(encoding="utf-8"))
    num_frames = int(queries["num_frames"])
    template = str(queries["frame_path_template"])
    positions = {
        s["seed_id"]: (float(s["initial_centroid"][0]), float(s["initial_centroid"][1]))
        for s in queries["seeds"]
    }
    for t in range(1, num_frames):
        dets = segment_nuclei(load_grayscale_frame(workspace / template.format(index=t)))
        if not dets:
            continue
        for sid, (px, py) in list(positions.items()):
            best = min(dets, key=lambda d: math.hypot(d["cx"] - px, d["cy"] - py))
            if math.hypot(best["cx"] - px, best["cy"] - py) <= 35.0:
                positions[sid] = (float(best["cx"]), float(best["cy"]))

    return {
        "lineages": {
            sid: {
                "divided": False,
                "mitosis_frames": [],
                "final_descendant_count": 1,
                "final_centroids": [[round(x, 2), round(y, 2)]],
            }
            for sid, (x, y) in positions.items()
        }
    }


def make_isolated_workspace(tmp_root: Path) -> Path:
    ws = tmp_root / "workspace"
    shutil.copytree(ASSETS_DIR, ws)
    return ws


def main() -> None:
    ap = argparse.ArgumentParser(description="Control tests for bio-mitosis-lineage-001")
    ap.add_argument(
        "--write-validation",
        default=None,
        help="Optional path to write validation/local_validation.json",
    )
    args = ap.parse_args()

    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    queries = json.loads((ASSETS_DIR / "queries.json").read_text(encoding="utf-8"))
    results: dict[str, dict] = {}
    solver_runtime_sec = None
    solver_report = None

    def record(name: str, expected: int, reward: int, report: dict, extra: dict | None = None) -> None:
        passed = reward == expected
        entry = {
            "expected_reward": expected,
            "actual_reward": reward,
            "passed": passed,
            "lineages_passed": report.get("lineages_passed"),
            "mitosis_f1": report.get("mitosis_f1"),
            "final_descendants_matched": report.get("final_descendants_matched"),
            "error": report.get("error"),
        }
        if extra:
            entry.update(extra)
        results[name] = entry
        status = "PASS" if passed else "FAIL"
        print(
            f"[{status}] {name:34s} expected={expected} got={reward} "
            f"lineages={report.get('lineages_passed')}/{report.get('lineages_total')} "
            f"mit_f1={report.get('mitosis_f1')} desc={report.get('final_descendants_matched')}/{report.get('final_descendants_total')}"
        )
        assert passed, f"Control {name} failed: expected {expected}, got {reward} ({report})"

    # 1. Positive control: exact GT (ST_SEG full-nucleus centroids)
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        (ws / "answer.json").write_text(
            json.dumps(build_exact_gt_answer(gt, use_tra_centroids=False), indent=2), encoding="utf-8"
        )
        rew, rep, _ = run_verifier(ws)
        record("pos_exact_gt_st_centroids", 1, rew, rep)

    # 2. Positive control: exact GT (GT_TRA marker centroids)
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        (ws / "answer.json").write_text(
            json.dumps(build_exact_gt_answer(gt, use_tra_centroids=True), indent=2), encoding="utf-8"
        )
        rew, rep, _ = run_verifier(ws)
        record("pos_exact_gt_tra_centroids", 1, rew, rep)

    # 3. Positive control: independent solution/solve.sh in strictly isolated workspace
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_PYTHON"] = sys.executable
        t0 = time.perf_counter()
        proc = subprocess.run(["bash", str(SOLVE_SH)], env=env, capture_output=True, text=True, check=False)
        solver_runtime_sec = round(time.perf_counter() - t0, 3)
        if proc.returncode != 0:
            raise AssertionError(f"solve.sh failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        assert solver_runtime_sec < 180.0, f"Solver exceeded 180s budget: {solver_runtime_sec:.2f}s"
        rew, rep, _ = run_verifier(ws)
        solver_report = rep
        record(
            "pos_reference_solver_solve_sh",
            1,
            rew,
            rep,
            extra={
                "runtime_sec": solver_runtime_sec,
                "mitosis_timing_mae_frames": rep.get("mitosis_timing_mae_frames"),
                "mitosis_timing_max_err_frames": rep.get("mitosis_timing_max_err_frames"),
                "centroid_error_mean_px": rep.get("centroid_error_mean_px"),
                "centroid_error_max_px": rep.get("centroid_error_max_px"),
            },
        )

    # 4. Negative control: constant-position baseline (no motion, no division)
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        const_ans = {
            "lineages": {
                s["seed_id"]: {
                    "divided": False,
                    "mitosis_frames": [],
                    "final_descendant_count": 1,
                    "final_centroids": [list(s["initial_centroid"])],
                }
                for s in queries["seeds"]
            }
        }
        (ws / "answer.json").write_text(json.dumps(const_ans, indent=2), encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_constant_position", 0, rew, rep)

    # 5. Negative control: real NN tracking across all 60 frames WITHOUT mitosis detection
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        nn_ans = build_nn_no_mitosis_answer(ws)
        (ws / "answer.json").write_text(json.dumps(nn_ans, indent=2), encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_nn_tracking_no_mitosis", 0, rew, rep)

    # 6. Negative control: permuted seed IDs
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        exact = build_exact_gt_answer(gt)
        sids = sorted(exact["lineages"].keys())
        rotated = {sids[i]: exact["lineages"][sids[(i + 1) % len(sids)]] for i in range(len(sids))}
        (ws / "answer.json").write_text(json.dumps({"lineages": rotated}, indent=2), encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_permuted_seed_ids", 0, rew, rep)

    # 7. Negative control: single mitosis frame shifted by +3 (beyond +/-2 tolerance)
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        shifted = build_exact_gt_answer(gt)
        target_sid = next(sid for sid, v in shifted["lineages"].items() if v["divided"])
        shifted["lineages"][target_sid]["mitosis_frames"][0] += 3
        shifted["lineages"][target_sid]["mitosis_frames"].sort()
        (ws / "answer.json").write_text(json.dumps(shifted, indent=2), encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_mitosis_shifted_beyond_tol", 0, rew, rep)

    # 8. Negative control: dropped descendant on one dividing lineage
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        dropped = build_exact_gt_answer(gt)
        target_sid = next(sid for sid, v in dropped["lineages"].items() if v["final_descendant_count"] >= 2)
        dropped["lineages"][target_sid]["final_centroids"].pop()
        dropped["lineages"][target_sid]["final_descendant_count"] -= 1
        (ws / "answer.json").write_text(json.dumps(dropped, indent=2), encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_missing_one_descendant", 0, rew, rep)

    # 9. Negative control: duplicate JSON keys
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        exact_txt = json.dumps(build_exact_gt_answer(gt), indent=2)
        dup_entry = json.dumps(build_exact_gt_answer(gt)["lineages"]["seed_01"])
        # Inject duplicate "seed_01" inside "lineages"
        idx = exact_txt.find('"seed_01":')
        assert idx > 0
        dup_txt = exact_txt[:idx] + f'"seed_01": {dup_entry},\n    ' + exact_txt[idx:]
        (ws / "answer.json").write_text(dup_txt, encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_duplicate_json_keys", 0, rew, rep)

    # 10. Negative control: NaN coordinate
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        nan_ans = build_exact_gt_answer(gt)
        nan_ans["lineages"]["seed_01"]["final_centroids"][0][0] = float("nan")
        (ws / "answer.json").write_text(json.dumps(nan_ans, allow_nan=True), encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_nan_coordinate", 0, rew, rep)

    # 11. Negative control: missing answer.json
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        rew, rep, _ = run_verifier(ws)
        record("neg_missing_answer_file", 0, rew, rep)

    # 12. Negative control: extra root key
    with tempfile.TemporaryDirectory(prefix="vle_ctrl_") as td:
        ws = make_isolated_workspace(Path(td))
        extra_root = build_exact_gt_answer(gt)
        extra_root["unexpected"] = True
        (ws / "answer.json").write_text(json.dumps(extra_root, indent=2), encoding="utf-8")
        rew, rep, _ = run_verifier(ws)
        record("neg_extra_root_key", 0, rew, rep)

    print(f"\nALL {len(results)} / {len(results)} CONTROL TESTS PASSED (solver runtime: {solver_runtime_sec:.2f}s)!")

    if args.write_validation:
        assets_bytes = sum(p.stat().st_size for p in ASSETS_DIR.rglob("*") if p.is_file())
        val_payload = {
            "task_id": "bio-mitosis-lineage-001",
            "source_dataset": gt["meta"]["source_dataset"],
            "source_url": gt["meta"]["source_url"],
            "source_license": gt["meta"]["source_license"],
            "source_archive_sha256": gt["meta"]["source_archive_sha256"],
            "assets_total_bytes": assets_bytes,
            "assets_total_mb": round(assets_bytes / (1024 * 1024), 2),
            "queries_sha256": hashlib.sha256((ASSETS_DIR / "queries.json").read_bytes()).hexdigest(),
            "gt_sha256": hashlib.sha256(GT_PATH.read_bytes()).hexdigest(),
            "final_instance_mask_sha256": gt["meta"]["final_instance_mask_sha256"],
            "reference_solver": {
                "runtime_sec": solver_runtime_sec,
                "reward": solver_report["reward"],
                "lineages_passed": solver_report["lineages_passed"],
                "lineages_total": solver_report["lineages_total"],
                "division_accuracy": solver_report["division_accuracy"],
                "mitosis_f1": solver_report["mitosis_f1"],
                "mitosis_timing_mae_frames": solver_report["mitosis_timing_mae_frames"],
                "mitosis_timing_max_err_frames": solver_report["mitosis_timing_max_err_frames"],
                "descendant_count_accuracy": solver_report["descendant_count_accuracy"],
                "final_descendants_matched": solver_report["final_descendants_matched"],
                "final_descendants_total": solver_report["final_descendants_total"],
                "final_descendant_accuracy": solver_report["final_descendant_accuracy"],
                "centroid_error_mean_px": solver_report["centroid_error_mean_px"],
                "centroid_error_max_px": solver_report["centroid_error_max_px"],
            },
            "controls_passed": sum(1 for v in results.values() if v["passed"]),
            "controls_total": len(results),
            "control_matrix": results,
        }
        out_p = Path(args.write_validation)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(val_payload, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote validation report to {out_p}")


if __name__ == "__main__":
    main()
