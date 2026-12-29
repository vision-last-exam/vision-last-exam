"""Offline deterministic verifier for `trans-swir-drones-001`."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import json
import math
import sys
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_DRONES_PER_CLIP = 50
ANCHOR_KEYS = ("start", "mid", "end")


def min_cost_assignment(cost: list[list[float]]) -> list[tuple[int, int]]:
    """Exact Hungarian (Kuhn-Munkres) algorithm for rectangular cost matrix (rows <= cols or cols < rows)."""
    n_rows = len(cost)
    n_cols = len(cost[0]) if n_rows else 0
    if n_rows == 0 or n_cols == 0:
        return []
    transposed = False
    if n_rows > n_cols:
        cost = [[cost[r][c] for r in range(n_rows)] for c in range(n_cols)]
        n_rows, n_cols = n_cols, n_rows
        transposed = True
    u = [0.0] * (n_rows + 1)
    v = [0.0] * (n_cols + 1)
    p = [0] * (n_cols + 1)
    way = [0] * (n_cols + 1)
    inf = float("inf")
    for i in range(1, n_rows + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (n_cols + 1)
        used = [False] * (n_cols + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = inf
            j1 = 0
            row_i0 = cost[i0 - 1]
            for j in range(1, n_cols + 1):
                if not used[j]:
                    cur = row_i0[j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n_cols + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    pairs: list[tuple[int, int]] = []
    for j in range(1, n_cols + 1):
        if p[j] > 0:
            r, c = p[j] - 1, j - 1
            pairs.append((c, r) if transposed else (r, c))
    return pairs


def reject_constants(token: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {token}")


def strict_object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string object key")
        ks = k.strip()
        if k in out or ks in seen_stripped:
            raise ValueError(f"Duplicate or whitespace-colliding key: {k!r}")
        out[k] = v
        seen_stripped.add(ks)
    return out


def parse_decimal_token(raw: str) -> Decimal:
    try:
        d = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric token: {raw!r}") from exc
    if not d.is_finite():
        raise ValueError(f"Non-finite numeric token: {raw!r}")
    # Guard against extreme exponents (e.g. 1e350) that overflow float or blow up squaring
    if abs(d) > Decimal("1e12"):
        raise ValueError(f"Numeric magnitude out of range: {raw!r}")
    return d


def is_strict_decimal(v: object) -> bool:
    return isinstance(v, Decimal) and v.is_finite()


def load_strict_json(path: Path) -> object:
    if path.is_symlink():
        raise ValueError("Submission file must not be a symlink")
    if not path.is_file():
        raise FileNotFoundError(f"Submission file not found: {path}")
    size = path.stat().st_size
    if size == 0:
        raise ValueError("Submission file is empty")
    if size > MAX_BYTES:
        raise ValueError(f"Submission exceeds maximum size ({size} > {MAX_BYTES} bytes)")
    raw = path.read_bytes().decode("utf-8")
    return json.loads(
        raw,
        parse_float=parse_decimal_token,
        parse_int=parse_decimal_token,
        parse_constant=reject_constants,
        object_pairs_hook=strict_object_pairs,
    )


def sq_dist_dec(p: tuple[Decimal, Decimal], q: tuple[Decimal, Decimal]) -> Decimal:
    dx = p[0] - q[0]
    dy = p[1] - q[1]
    return dx * dx + dy * dy


def grade(answer_path: Path, gt_path: Path) -> tuple[int, dict]:
    gt = json.loads(
        gt_path.read_text(encoding="utf-8"),
        parse_float=Decimal,
        parse_int=Decimal,
    )
    ref_clips: dict = gt["clips"]
    tol = Decimal(str(gt["pos_tol_px"]))
    tol_sq = tol * tol
    W = Decimal(str(gt["width"]))
    H = Decimal(str(gt["height"]))

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"clips"}:
        return 0, {"reward": 0, "valid": False, "error": 'Top-level JSON must have only the "clips" key'}

    sub_clips = sub["clips"]
    if not isinstance(sub_clips, dict) or set(sub_clips.keys()) != set(ref_clips.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Clip key set mismatch"}

    tot_ref = tot_sub = tot_tp = clips_pass = 0
    worst_px = 0.0
    per_clip: dict[str, dict] = {}

    for cid in sorted(ref_clips.keys()):
        r_list = ref_clips[cid]
        s_list = sub_clips[cid]
        if not isinstance(s_list, list) or len(s_list) > MAX_DRONES_PER_CLIP:
            return 0, {
                "reward": 0,
                "valid": False,
                "error": f"{cid}: must be a JSON array of <= {MAX_DRONES_PER_CLIP} tracks",
            }

        parsed: list[dict[str, tuple[Decimal, Decimal]]] = []
        for idx, item in enumerate(s_list):
            if not isinstance(item, dict) or set(item.keys()) != set(ANCHOR_KEYS):
                return 0, {
                    "reward": 0,
                    "valid": False,
                    "error": f"{cid}[{idx}]: must have exact keys start, mid, end",
                }
            rec: dict[str, tuple[Decimal, Decimal]] = {}
            for ak in ANCHOR_KEYS:
                pt = item[ak]
                if not isinstance(pt, list) or len(pt) != 2 or not (is_strict_decimal(pt[0]) and is_strict_decimal(pt[1])):
                    return 0, {
                        "reward": 0,
                        "valid": False,
                        "error": f"{cid}[{idx}].{ak}: must be [x, y] finite numbers",
                    }
                x, y = pt[0], pt[1]
                if not (Decimal(0) <= x < W and Decimal(0) <= y < H):
                    return 0, {
                        "reward": 0,
                        "valid": False,
                        "error": f"{cid}[{idx}].{ak}: coordinates out of [0, {W}) x [0, {H})",
                    }
                rec[ak] = (x, y)
            parsed.append(rec)

        nr = len(r_list)
        ns = len(parsed)
        tot_ref += nr
        tot_sub += ns

        tp = 0
        c_max_px = 0.0
        if nr > 0 and ns > 0:
            BIG = 1e9
            C = [[BIG] * ns for _ in range(nr)]
            edge_max_px = [[0.0] * ns for _ in range(nr)]
            r_pts_all = [
                {ak: (r[ak][0], r[ak][1]) for ak in ANCHOR_KEYS}
                for r in r_list
            ]
            for i, r_pts in enumerate(r_pts_all):
                for j, s in enumerate(parsed):
                    d_sqs = [sq_dist_dec(s[ak], r_pts[ak]) for ak in ANCHOR_KEYS]
                    # Exact inclusive Decimal threshold check AND strict Voronoi nearest-GT-center ownership
                    # (no anchor may be closer to or equidistant with another GT drone at the same anchor frame).
                    if all(dsq <= tol_sq for dsq in d_sqs):
                        strictly_nearest = True
                        for k_ak, ak in enumerate(ANCHOR_KEYS):
                            d_own = d_sqs[k_ak]
                            for other_i, other_pts in enumerate(r_pts_all):
                                if other_i != i and sq_dist_dec(s[ak], other_pts[ak]) <= d_own:
                                    strictly_nearest = False
                                    break
                            if not strictly_nearest:
                                break
                        if strictly_nearest:
                            ds = [math.sqrt(float(dsq)) for dsq in d_sqs]
                            edge_max_px[i][j] = max(ds)
                            C[i][j] = max(ds) + 1e-3 * sum(ds)
            for i, j in min_cost_assignment(C):
                if C[i][j] < BIG:
                    tp += 1
                    c_max_px = max(c_max_px, edge_max_px[i][j])
                    worst_px = max(worst_px, edge_max_px[i][j])

        ok = (tp == nr and ns == nr)
        clips_pass += int(ok)
        tot_tp += tp
        per_clip[cid] = {
            "pass": ok,
            "tp": tp,
            "expected": nr,
            "submitted": ns,
            "max_anchor_err_px": round(c_max_px, 2),
        }

    reward = 1 if clips_pass == len(ref_clips) else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "clips_passed": clips_pass,
        "clips_total": len(ref_clips),
        "tp": tot_tp,
        "expected_total": tot_ref,
        "submitted_total": tot_sub,
        "worst_anchor_err_px": round(worst_px, 2),
        "per_clip": per_clip,
    }


def main() -> int:
    if len(sys.argv) != 4:
        sys.stderr.write("Usage: evaluate.py <answer.json> <reward.txt> <report.json>\n")
        return 2
    answer_path = Path(sys.argv[1])
    reward_path = Path(sys.argv[2])
    report_path = Path(sys.argv[3])
    gt_path = Path(__file__).resolve().parent / "ground_truth.json"

    try:
        reward, report = grade(answer_path, gt_path)
    except Exception as exc:
        reward = 0
        report = {"reward": 0, "valid": False, "error": f"Verifier internal error: {exc}"}

    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
