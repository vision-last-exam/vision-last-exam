#!/usr/bin/env python3
from __future__ import annotations
import json, math, os
from pathlib import Path

NETS = ("N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08")


def is_strict_number(val: object) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    try:
        return math.isfinite(float(val))
    except (OverflowError, ValueError):
        return False


def load_json_strict(path: Path):
    def no_dups(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            out[k] = v
        return out
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_dups)


def write_outputs(log_dir: Path, reward: int, report: dict) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def match_points(preds, gts, tol):
    n_p, n_g = len(preds), len(gts)
    if n_p == 0 or n_g == 0:
        return 0, []
    dists = [[math.hypot(p["x"] - g[0], p["y"] - g[1]) for g in gts] for p in preds]
    if n_p <= 8 and n_g <= 8:
        best_k = 0
        best_ds = []
        used_p = [False] * n_p

        def dfs(gi, k, cur_ds):
            nonlocal best_k, best_ds
            if gi == n_g:
                if k > best_k or (k == best_k and sum(cur_ds) < sum(best_ds)):
                    best_k = k
                    best_ds = list(cur_ds)
                return
            if k + (n_g - gi) < best_k:
                return
            for pi in range(n_p):
                if not used_p[pi] and dists[pi][gi] <= tol:
                    used_p[pi] = True
                    cur_ds.append(dists[pi][gi])
                    dfs(gi + 1, k + 1, cur_ds)
                    cur_ds.pop()
                    used_p[pi] = False
            dfs(gi + 1, k, cur_ds)

        dfs(0, 0, [])
        return best_k, [round(d, 2) for d in best_ds]
    pairs = sorted(((dists[i][j], i, j) for i in range(n_p) for j in range(n_g) if dists[i][j] <= tol))
    up, ug, ds = set(), set(), []
    for d, i, j in pairs:
        if i not in up and j not in ug:
            up.add(i)
            ug.add(j)
            ds.append(round(d, 2))
    return len(ds), ds


def main() -> None:
    ws = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    gt = json.loads((Path(__file__).resolve().parent / "ground_truth.json").read_text(encoding="utf-8"))
    tol = float(gt["match_radius_px"])
    W, H = gt["image_size"]

    ans_path = ws / "answer.json"
    report = {"reward": 0, "schema_valid": False, "errors": [], "tolerance_px": tol}
    if not ans_path.is_file():
        report["errors"].append("Missing /workspace/answer.json")
        write_outputs(log_dir, 0, report)
        return
    try:
        pred = load_json_strict(ans_path)
    except Exception as exc:
        report["errors"].append(f"Invalid JSON: {exc}")
        write_outputs(log_dir, 0, report)
        return
    if not isinstance(pred, dict) or set(pred.keys()) != set(NETS):
        report["errors"].append(f"Top-level keys must be exact {list(NETS)}")
        write_outputs(log_dir, 0, report)
        return

    nets_passed = 0
    total_tp = total_fp = total_fn = total_gt = 0
    details = {}
    for nid in NETS:
        arr = pred[nid]
        if not isinstance(arr, list) or len(arr) > 50:
            report["errors"].append(f"{nid}: must be a list of at most 50 coordinate objects")
            write_outputs(log_dir, 0, report)
            return
        parsed = []
        for idx, item in enumerate(arr):
            if not isinstance(item, dict) or set(item.keys()) != {"x", "y"}:
                report["errors"].append(f"{nid}[{idx}]: must have exact keys ['x', 'y']")
                write_outputs(log_dir, 0, report)
                return
            if not (is_strict_number(item["x"]) and is_strict_number(item["y"])):
                report["errors"].append(f"{nid}[{idx}]: non-numeric or non-finite coordinate")
                write_outputs(log_dir, 0, report)
                return
            px, py = float(item["x"]), float(item["y"])
            if not (0.0 <= px < float(W) and 0.0 <= py < float(H)):
                report["errors"].append(f"{nid}[{idx}]: out of bounds [0,{W})x[0,{H})")
                write_outputs(log_dir, 0, report)
                return
            parsed.append({"x": px, "y": py})
        gts = gt["nets"][nid]["gates"]
        tp, m_ds = match_points(parsed, gts, tol)
        fp = len(parsed) - tp
        fn = len(gts) - tp
        passed = (len(parsed) == len(gts) and tp == len(gts))
        if passed:
            nets_passed += 1
        total_tp += tp
        total_fp += fp
        total_fn += fn
        total_gt += len(gts)
        details[nid] = {
            "passed": passed,
            "pred_count": len(parsed),
            "gt_count": len(gts),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "matched_dists_px": m_ds,
        }

    report["schema_valid"] = True
    report["nets_passed"] = nets_passed
    report["nets_total"] = len(NETS)
    report["total_tp"] = total_tp
    report["total_fp"] = total_fp
    report["total_fn"] = total_fn
    report["total_gt"] = total_gt
    report["nets"] = details
    reward = 1 if nets_passed == len(NETS) else 0
    report["reward"] = reward
    write_outputs(log_dir, reward, report)


if __name__ == "__main__":
    main()
