"""Offline deterministic verifier for `music-fugue-voices-001`."""
from __future__ import annotations

import json
import sys
from pathlib import Path

MAX_BYTES = 1_048_576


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


def load_strict_json(path: Path) -> object:
    if path.is_symlink():
        raise ValueError("Submission file must not be a symlink")
    if not path.is_file():
        raise FileNotFoundError(f"Submission file not found: {path}")
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f"Submission exceeds maximum size ({size} > {MAX_BYTES} bytes)")
    raw = path.read_bytes().decode("utf-8")
    return json.loads(raw, parse_constant=reject_constants, object_pairs_hook=strict_object_pairs)


def grade(answer_path: Path, gt_path: Path) -> tuple[int, dict]:
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    ref_segs: dict = gt["segments"]
    players: list[str] = gt["players"]
    p_set = set(players)

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"reward": 0, "valid": False, "error": str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {"segments"}:
        return 0, {"reward": 0, "valid": False, "error": "Top-level JSON must have only the \"segments\" key"}

    sub_segs = sub["segments"]
    if not isinstance(sub_segs, dict) or set(sub_segs.keys()) != set(ref_segs.keys()):
        return 0, {"reward": 0, "valid": False, "error": "Segment key set mismatch"}

    seg_ok = dec_ok = dec_tot = 0
    per_player_err = {p: 0 for p in players}
    wrong = []

    for sid in sorted(ref_segs.keys()):
        rrec = ref_segs[sid]
        srec = sub_segs[sid]
        if not isinstance(srec, dict) or set(srec.keys()) != p_set:
            return 0, {"reward": 0, "valid": False, "error": f"{sid}: must have exact player keys {players}"}
        all_match = True
        for p in players:
            val = srec[p]
            if not isinstance(val, bool):
                return 0, {"reward": 0, "valid": False, "error": f"{sid}.{p}: must be a boolean"}
            dec_tot += 1
            if val == bool(rrec[p]):
                dec_ok += 1
            else:
                all_match = False
                per_player_err[p] += 1
        if all_match:
            seg_ok += 1
        else:
            wrong.append({"segment": sid, "pred": srec, "gt": rrec})

    reward = 1 if seg_ok == len(ref_segs) else 0
    return reward, {
        "reward": reward,
        "valid": True,
        "segments_exact": seg_ok,
        "segments_total": len(ref_segs),
        "decisions_correct": dec_ok,
        "decisions_total": dec_tot,
        "per_player_errors": per_player_err,
        "wrong": wrong[:10],
    }


def main():
    if len(sys.argv) != 4:
        print("Usage: evaluate.py <answer.json> <reward.txt> <report.json>", file=sys.stderr)
        sys.exit(2)
    ans_p, rew_p, rep_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    gt_p = Path(__file__).resolve().parent / "gt.json"
    rew_p.parent.mkdir(parents=True, exist_ok=True)
    rep_p.parent.mkdir(parents=True, exist_ok=True)
    try:
        reward, report = grade(ans_p, gt_p)
    except Exception as exc:
        reward, report = 0, {"reward": 0, "valid": False, "error": f"Unexpected verifier error: {exc}"}
    rew_p.write_text(f"{reward}\n", encoding="utf-8")
    rep_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    sys.exit(0)


if __name__ == "__main__":
    main()
