#!/usr/bin/env python3
"""Strict deterministic verifier for ind-thermography-void-001.

Reward is 1 iff /workspace/answer.json has exactly the key "defects" whose
value is an array of four finite [x, y] pixel-centre pairs that admit a
one-to-one matching to the four ground-truth defect centres within 8.0 px.
Malformed input exits 0 with reward 0.
"""
import argparse
import json
import math
import sys
from pathlib import Path

TASK = "vle/ind-thermography-void-001"


def unique_object_fields(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        out[key] = value
    return out


def reject_constant(token):
    raise ValueError(f"non-finite JSON constant not allowed: {token}")


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report["reward"] = float(reward)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def perfect_matching(adj, n):
    """Kuhn bipartite matching: adj[u] = list of v neighbours; returns bool."""
    match_v = [-1] * n

    def dfs(u, seen):
        for v in adj[u]:
            if seen[v]:
                continue
            seen[v] = True
            if match_v[v] == -1 or dfs(match_v[v], seen):
                match_v[v] = u
                return True
        return False

    for u in range(n):
        if not dfs(u, [False] * n):
            return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True, type=Path)
    ap.add_argument("--pred", required=True, type=Path)
    ap.add_argument("--reward", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    expected = [(float(x), float(y)) for x, y in gt["defects"]]
    tol = float(gt["tolerance_px"])
    width = float(gt["image_width"])
    height = float(gt["image_height"])
    if len(expected) != 4:
        raise RuntimeError("invalid ground truth")

    report = {
        "task": TASK,
        "valid_format": False,
        "expected_count": len(expected),
        "predicted_count": None,
        "tolerance_px": tol,
        "reward": 0.0,
        "error": None,
    }
    reward = 0

    if not args.pred.exists() or not args.pred.is_file():
        report["error"] = f"prediction file not found or not a file: {args.pred}"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    try:
        text = args.pred.read_text(encoding="utf-8")
    except Exception as exc:
        report["error"] = f"cannot read UTF-8 prediction: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    if not text.strip():
        report["error"] = "empty prediction file"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    try:
        pred = json.loads(text, object_pairs_hook=unique_object_fields, parse_constant=reject_constant)
    except Exception as exc:
        report["error"] = f"invalid JSON: {exc}"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    if not isinstance(pred, dict):
        report["error"] = "top-level JSON value must be an object"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    if set(pred.keys()) != {"defects"}:
        report["error"] = f"top-level keys must be exactly ['defects']; got {sorted(pred.keys())}"
        write_outputs(args.reward, args.report, 0, report)
        return 0
    raw = pred["defects"]
    if not isinstance(raw, list) or len(raw) != 4:
        report["error"] = "'defects' must be a JSON array of exactly 4 [x,y] pairs"
        write_outputs(args.reward, args.report, 0, report)
        return 0

    preds = []
    for i, item in enumerate(raw):
        if not isinstance(item, list) or len(item) != 2:
            report["error"] = f"defects[{i}] must be a two-element array [x,y]"
            write_outputs(args.reward, args.report, 0, report)
            return 0
        pair = []
        for j, val in enumerate(item):
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                report["error"] = f"defects[{i}][{j}] must be a JSON number"
                write_outputs(args.reward, args.report, 0, report)
                return 0
            f = float(val)
            if not math.isfinite(f):
                report["error"] = f"defects[{i}][{j}] must be finite"
                write_outputs(args.reward, args.report, 0, report)
                return 0
            pair.append(f)
        x, y = pair
        if not (0.0 <= x < width and 0.0 <= y < height):
            report["error"] = f"defects[{i}] outside image bounds: {pair}"
            write_outputs(args.reward, args.report, 0, report)
            return 0
        preds.append((x, y))

    report["valid_format"] = True
    report["predicted_count"] = len(preds)
    adj = []
    for p in preds:
        neigh = []
        for k, e in enumerate(expected):
            if math.hypot(p[0] - e[0], p[1] - e[1]) <= tol:
                neigh.append(k)
        adj.append(neigh)
    ok = perfect_matching(adj, len(expected))
    report["matched_all"] = ok
    report["reward"] = 1.0 if ok else 0.0
    if not ok:
        report["error"] = "defect centres do not admit a one-to-one match within tolerance"
    write_outputs(args.reward, args.report, 1 if ok else 0, report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"evaluate.py internal error: {exc}", file=sys.stderr)
        sys.exit(2)
