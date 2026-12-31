#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for vle/art-tapestry-reassemble-001."""
import argparse
import json
import os
import sys

MAX_ANSWER_BYTES = 65536


def _reject_constant(token: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {token!r}")


def _no_dup_pairs(pairs):
    obj = {}
    seen_stripped = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string JSON object key")
        ks = k.strip()
        if k in obj or ks in seen_stripped:
            raise ValueError(f"Duplicate or whitespace-colliding JSON key: {k!r}")
        obj[k] = v
        seen_stripped.add(ks)
    return obj


def _strict_int(v, field_name: str) -> int:
    # Reject bools, floats (including 1.0), strings, None; accept arbitrary-precision ints safely.
    if type(v) is not int:
        raise ValueError(f"{field_name} must be an integer, got {type(v).__name__}")
    return v


def _safe_str(err: Exception) -> str:
    # Sanitize any unpaired surrogates so writing JSON/logs never fails.
    return str(err).encode("utf-8", errors="replace").decode("utf-8")


def evaluate(gt_path: str, pred_path: str) -> tuple[int, dict]:
    with open(gt_path, "r", encoding="utf-8") as f:
        gt = json.load(f)

    grid_r = int(gt["grid_rows"])
    grid_c = int(gt["grid_cols"])
    anchor_id = int(gt["anchor_id"])
    gt_by_id = {int(p["id"]): p for p in gt["pieces"]}
    expected_ids = set(gt_by_id.keys())
    expected_cells = {(r, c) for r in range(grid_r) for c in range(grid_c)}
    total_non_anchor = len(expected_ids) - 1
    total_neighbors = grid_r * (grid_c - 1) + (grid_r - 1) * grid_c

    report = {
        "task_id": "art-tapestry-reassemble-001",
        "valid_schema": False,
        "error": None,
        "reward": 0,
        "anchor_correct": False,
        "exact_pos_rot_non_anchor": 0,
        "total_non_anchor": total_non_anchor,
        "exact_pos_rot_pct": 0.0,
        "exact_pos_non_anchor": 0,
        "exact_pos_pct": 0.0,
        "rot_acc_non_anchor": 0,
        "rot_acc_pct": 0.0,
        "rot_parity_acc_non_anchor": 0,
        "rot_parity_acc_pct": 0.0,
        "sra_directed_neighbors": 0,
        "sra_undirected_neighbors": 0,
        "total_neighbors": total_neighbors,
        "sra_directed_pct": 0.0,
        "sra_undirected_pct": 0.0,
    }

    try:
        if not os.path.isfile(pred_path):
            report["error"] = "answer.json not found"
            return 0, report

        raw = open(pred_path, "rb").read()
        if len(raw) == 0:
            report["error"] = "answer.json is empty"
            return 0, report
        if len(raw) > MAX_ANSWER_BYTES:
            report["error"] = f"answer.json exceeds {MAX_ANSWER_BYTES} bytes"
            return 0, report
        if raw.startswith(b"\xef\xbb\xbf"):
            report["error"] = "UTF-8 BOM is not allowed"
            return 0, report

        text = raw.decode("utf-8")
        data = json.loads(
            text,
            object_pairs_hook=_no_dup_pairs,
            parse_constant=_reject_constant,
        )

        if not isinstance(data, dict) or set(data.keys()) != {"pieces"}:
            report["error"] = "top-level JSON object must have exactly one key: 'pieces'"
            return 0, report

        pieces = data["pieces"]
        if not isinstance(pieces, list) or len(pieces) != len(expected_ids):
            report["error"] = f"'pieces' must be a list of exactly {len(expected_ids)} objects"
            return 0, report

        pred_by_id = {}
        seen_cells = set()
        expected_keys = {"id", "row", "col", "rotation"}
        for idx, item in enumerate(pieces):
            if not isinstance(item, dict) or set(item.keys()) != expected_keys:
                report["error"] = f"pieces[{idx}] must be an object with exact keys {sorted(expected_keys)}"
                return 0, report

            fid = _strict_int(item["id"], f"pieces[{idx}].id")
            r = _strict_int(item["row"], f"pieces[{idx}].row")
            c = _strict_int(item["col"], f"pieces[{idx}].col")
            rot = _strict_int(item["rotation"], f"pieces[{idx}].rotation")

            if fid not in expected_ids or fid in pred_by_id:
                report["error"] = f"invalid or duplicate fragment id at pieces[{idx}]"
                return 0, report
            if (r, c) not in expected_cells or (r, c) in seen_cells:
                report["error"] = f"out-of-range or duplicate grid cell at pieces[{idx}]"
                return 0, report
            if rot not in (0, 90, 180, 270):
                report["error"] = f"invalid rotation at pieces[{idx}] (must be 0, 90, 180, or 270)"
                return 0, report

            pred_by_id[fid] = (r, c, rot)
            seen_cells.add((r, c))

        if set(pred_by_id.keys()) != expected_ids or seen_cells != expected_cells:
            report["error"] = "incomplete 5x5 bijection"
            return 0, report

        report["valid_schema"] = True

        exact_pr = 0
        exact_p = 0
        rot_ok = 0
        parity_ok = 0
        for fid, g in gt_by_id.items():
            pr, pc, prot = pred_by_id[fid]
            gr, gc, grot = int(g["row"]), int(g["col"]), int(g["rotation"])
            if fid == anchor_id:
                report["anchor_correct"] = (pr == gr and pc == gc and prot == grot)
                continue
            if pr == gr and pc == gc and prot == grot:
                exact_pr += 1
            if pr == gr and pc == gc:
                exact_p += 1
            if prot == grot:
                rot_ok += 1
            if (prot % 180) == (grot % 180):
                parity_ok += 1

        report["exact_pos_rot_non_anchor"] = exact_pr
        report["exact_pos_non_anchor"] = exact_p
        report["rot_acc_non_anchor"] = rot_ok
        report["rot_parity_acc_non_anchor"] = parity_ok
        report["exact_pos_rot_pct"] = round(100.0 * exact_pr / total_non_anchor, 2)
        report["exact_pos_pct"] = round(100.0 * exact_p / total_non_anchor, 2)
        report["rot_acc_pct"] = round(100.0 * rot_ok / total_non_anchor, 2)
        report["rot_parity_acc_pct"] = round(100.0 * parity_ok / total_non_anchor, 2)

        pos_to_gt = {(int(p["row"]), int(p["col"])): p for p in gt["pieces"]}
        sra_dir = 0
        sra_undir = 0
        for p in gt["pieces"]:
            r, c = int(p["row"]), int(p["col"])
            ida, rota = int(p["id"]), int(p["rotation"])
            pa_r, pa_c, pa_rot = pred_by_id[ida]
            for dr, dc in ((0, 1), (1, 0)):
                nb = pos_to_gt.get((r + dr, c + dc))
                if nb is None:
                    continue
                idb, rotb = int(nb["id"]), int(nb["rotation"])
                pb_r, pb_c, pb_rot = pred_by_id[idb]
                if pb_r == pa_r + dr and pb_c == pa_c + dc and pa_rot == rota and pb_rot == rotb:
                    sra_dir += 1
                if abs(pb_r - pa_r) + abs(pb_c - pa_c) == 1:
                    sra_undir += 1

        report["sra_directed_neighbors"] = sra_dir
        report["sra_undirected_neighbors"] = sra_undir
        report["sra_directed_pct"] = round(100.0 * sra_dir / total_neighbors, 2)
        report["sra_undirected_pct"] = round(100.0 * sra_undir / total_neighbors, 2)

        reward = 1 if (report["anchor_correct"] and exact_pr == total_non_anchor) else 0
        report["reward"] = reward
        return reward, report
    except Exception as exc:
        report["error"] = _safe_str(exc)
        return 0, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate art-tapestry-reassemble-001 predictions.")
    parser.add_argument("--gt", required=True, help="Path to ground-truth gt.json")
    parser.add_argument("--pred", required=True, help="Path to predicted answer.json")
    parser.add_argument("--reward", required=True, help="Path to write binary scalar reward.txt")
    parser.add_argument("--report", required=True, help="Path to write diagnostic report.json")
    args = parser.parse_args()

    reward, report = evaluate(args.gt, args.pred)

    os.makedirs(os.path.dirname(os.path.abspath(args.reward)), exist_ok=True)
    with open(args.reward, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{reward}\n")

    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, ensure_ascii=True)
        f.write("\n")

    print(
        f"valid_schema={report['valid_schema']} reward={reward} "
        f"exact={report['exact_pos_rot_non_anchor']}/{report['total_non_anchor']} "
        f"sra_dir={report['sra_directed_neighbors']}/{report['total_neighbors']}"
        + (f" error={report['error']}" if report["error"] else "")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
