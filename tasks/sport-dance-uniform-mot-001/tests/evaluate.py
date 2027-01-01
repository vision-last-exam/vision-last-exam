#!/usr/bin/env python3
"""Strict deterministic verifier for sport-dance-uniform-mot-001."""
from __future__ import annotations

import json
import os
from pathlib import Path


def _reject_surrogates(obj: object) -> None:
    if isinstance(obj, str):
        for ch in obj:
            if 0xD800 <= ord(ch) <= 0xDFFF:
                raise ValueError("Unpaired UTF-16 surrogate in JSON string")
    elif isinstance(obj, list):
        for item in obj:
            _reject_surrogates(item)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _reject_surrogates(k)
            _reject_surrogates(v)


def _no_dup_pairs(pairs: list[tuple[str, object]]) -> dict:
    out: dict = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string JSON key")
        _reject_surrogates(k)
        ks = k.strip()
        if k != ks:
            raise ValueError(f"Whitespace-padded JSON key forbidden: {k!r}")
        if k in out or ks in seen_stripped:
            raise ValueError(f"Duplicate or colliding JSON key: {k!r}")
        out[k] = v
        seen_stripped.add(ks)
    return out


def _reject_const(tok: str) -> object:
    raise ValueError(f"Non-standard JSON constant forbidden: {tok!r}")


def _bounded_num(tok: str) -> str:
    if len(tok) > 64:
        raise ValueError("Numeric token exceeds 64 chars")
    return tok


def _write_result(log_dir: Path, reward: int, report: dict) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def evaluate(gt_path: Path, pred_path: Path, log_dir: Path) -> int:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_clips: dict = gt["clips"]
    expected_cids = sorted(gt_clips.keys())

    if not pred_path.is_file():
        _write_result(log_dir, 0, {"passed": False, "reward": 0, "error": f"Missing {pred_path}"})
        return 0

    try:
        raw_bytes = pred_path.read_bytes()
        if len(raw_bytes) == 0 or len(raw_bytes) > 256 * 1024:
            raise ValueError("Prediction file empty or exceeds 256 KiB limit")
        raw_text = raw_bytes.decode("utf-8")
        if raw_text.startswith("\ufeff") or not raw_text.strip():
            raise ValueError("Empty or UTF-8 BOM JSON is forbidden")
        pred = json.loads(
            raw_text,
            object_pairs_hook=_no_dup_pairs,
            parse_constant=_reject_const,
            parse_int=_bounded_num,
            parse_float=_bounded_num,
        )
        _reject_surrogates(pred)
    except Exception as exc:
        _write_result(log_dir, 0, {"passed": False, "reward": 0, "error": f"Invalid JSON: {exc}"})
        return 0

    if not isinstance(pred, dict) or set(pred.keys()) != {"clips"}:
        _write_result(log_dir, 0, {"passed": False, "reward": 0, "error": "Top-level JSON must have exact key {'clips'}"})
        return 0

    pred_clips = pred["clips"]
    if not isinstance(pred_clips, dict) or sorted(pred_clips.keys()) != expected_cids:
        _write_result(
            log_dir,
            0,
            {"passed": False, "reward": 0, "error": f"'clips' must contain exact keys {expected_cids}"},
        )
        return 0

    details: dict = {}
    all_ok = True
    matched_athletes = 0
    total_athletes = 0
    matched_ckpts = 0
    total_ckpts = 0
    exact_clips = 0

    req_keys = {"identity_mapping", "checkpoint_left_to_right_orders", "end_left_to_right_order"}

    for cid in expected_cids:
        g = gt_clips[cid]
        p = pred_clips[cid]
        g_map: dict[str, str] = g["identity_mapping"]
        g_ckpts: dict[str, list[str]] = g["checkpoint_left_to_right_orders"]
        g_ord: list[str] = g["end_left_to_right_order"]
        k = len(g_map)
        total_athletes += k
        total_ckpts += len(g_ckpts)

        if not isinstance(p, dict) or set(p.keys()) != req_keys:
            all_ok = False
            details[cid] = {"passed": False, "error": f"Must have exact keys {sorted(req_keys)}"}
            continue

        pmap = p["identity_mapping"]
        pckpts = p["checkpoint_left_to_right_orders"]
        pord = p["end_left_to_right_order"]
        expected_a = sorted(g_map.keys())
        expected_b = sorted(g_map.values())

        if (
            not isinstance(pmap, dict)
            or sorted(pmap.keys()) != expected_a
            or not all(isinstance(v, str) for v in pmap.values())
            or sorted(pmap.values()) != expected_b
        ):
            all_ok = False
            details[cid] = {
                "passed": False,
                "error": f"identity_mapping must be a valid bijection from {expected_a} to {expected_b}",
            }
            continue

        if not isinstance(pckpts, dict) or set(pckpts.keys()) != set(g_ckpts.keys()):
            all_ok = False
            details[cid] = {
                "passed": False,
                "error": f"checkpoint_left_to_right_orders must have exact frame keys {sorted(g_ckpts.keys())}",
            }
            continue

        ckpt_bad = False
        c_ckpt_matches = 0
        for fk, g_co in g_ckpts.items():
            p_co = pckpts[fk]
            if (
                not isinstance(p_co, list)
                or len(p_co) != k
                or not all(isinstance(v, str) for v in p_co)
                or sorted(p_co) != expected_a
            ):
                ckpt_bad = True
                break
            if p_co == g_co:
                c_ckpt_matches += 1
        if ckpt_bad:
            all_ok = False
            details[cid] = {
                "passed": False,
                "error": f"Every checkpoint order must be a permutation of {expected_a}",
            }
            continue

        if (
            not isinstance(pord, list)
            or len(pord) != k
            or not all(isinstance(v, str) for v in pord)
            or sorted(pord) != expected_a
        ):
            all_ok = False
            details[cid] = {
                "passed": False,
                "error": f"end_left_to_right_order must be a permutation of {expected_a}",
            }
            continue

        n_match = sum(1 for a in expected_a if pmap[a] == g_map[a])
        matched_athletes += n_match
        matched_ckpts += c_ckpt_matches
        map_ok = n_match == k
        ckpts_ok = c_ckpt_matches == len(g_ckpts)
        ord_ok = pord == g_ord
        c_ok = map_ok and ckpts_ok and ord_ok
        if c_ok:
            exact_clips += 1
        else:
            all_ok = False

        details[cid] = {
            "passed": c_ok,
            "mapping_exact": map_ok,
            "checkpoints_exact": ckpts_ok,
            "matched_checkpoints": c_ckpt_matches,
            "total_checkpoints": len(g_ckpts),
            "order_exact": ord_ok,
            "matched_athletes": n_match,
            "total_athletes": k,
            "pred_order": pord,
            "gt_order": g_ord,
        }

    reward = 1 if all_ok else 0
    report = {
        "passed": all_ok,
        "reward": reward,
        "exact_clips": exact_clips,
        "total_clips": len(expected_cids),
        "matched_athletes": matched_athletes,
        "total_athletes": total_athletes,
        "matched_checkpoints": matched_ckpts,
        "total_checkpoints": total_ckpts,
        "details": details,
    }
    _write_result(log_dir, reward, report)
    return reward


def main() -> None:
    gt_path = Path(os.environ.get("VLE_GT_PATH", Path(__file__).resolve().parent / "gt.json"))
    pred_path = Path(os.environ.get("VLE_PRED_PATH", "/workspace/answer.json"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    evaluate(gt_path, pred_path, log_dir)


if __name__ == "__main__":
    main()
