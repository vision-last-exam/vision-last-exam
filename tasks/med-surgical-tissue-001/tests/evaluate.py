"""Offline deterministic verifier for `med-surgical-tissue-001`.

Enforces strict JSON parsing (rejecting duplicate/whitespace-colliding keys,
NaN/Infinity, symlinks, oversize files, bad UTF-8, bool-as-number), exact clip &
landmark key bijection, image-bounds checks, and exact unrounded inclusive Euclidean
distance threshold.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

MAX_BYTES = 1_048_576
IMG_W = 1280.0
IMG_H = 1024.0


def reject_constants(token: str):
    raise ValueError(f'Non-standard JSON constant not allowed: {token}')


def strict_object_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError('Non-string object key')
        ks = k.strip()
        if k in out or ks in seen_stripped:
            raise ValueError(f'Duplicate or whitespace-colliding key: {k!r}')
        out[k] = v
        seen_stripped.add(ks)
    return out


def is_strict_finite_num(v: object) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    return math.isfinite(float(v))


def load_strict_json(path: Path) -> object:
    if path.is_symlink():
        raise ValueError('Submission file must not be a symlink')
    if not path.is_file():
        raise FileNotFoundError(f'Submission file not found: {path}')
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise ValueError(f'Submission exceeds maximum size ({size} > {MAX_BYTES} bytes)')
    raw = path.read_bytes().decode('utf-8')
    return json.loads(raw, parse_constant=reject_constants, object_pairs_hook=strict_object_pairs)


def grade(answer_path: Path, gt_path: Path) -> tuple[int, dict]:
    gt = json.loads(gt_path.read_text(encoding='utf-8'))
    ref_clips: dict[str, dict[str, list[float]]] = gt['clips']
    tol_px = float(gt['tolerance_px'])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {'reward': 0, 'valid': False, 'error': str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {'clips'}:
        return 0, {'reward': 0, 'valid': False, 'error': 'Top-level JSON must be an object with only the "clips" key'}

    sub_clips = sub['clips']
    if not isinstance(sub_clips, dict):
        return 0, {'reward': 0, 'valid': False, 'error': '"clips" must be a JSON object'}

    if set(sub_clips.keys()) != set(ref_clips.keys()):
        return 0, {
            'reward': 0,
            'valid': False,
            'error': f'Clip key mismatch (missing={sorted(set(ref_clips) - set(sub_clips))}, extra={sorted(set(sub_clips) - set(ref_clips))})',
        }

    total_pts = 0
    passed_pts = 0
    clips_passed = 0
    max_err = 0.0
    per_clip = {}

    for cid in sorted(ref_clips.keys()):
        r_pts = ref_clips[cid]
        s_pts = sub_clips[cid]
        if not isinstance(s_pts, dict) or set(s_pts.keys()) != set(r_pts.keys()):
            return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: landmark key mismatch'}

        clip_ok = True
        clip_max = 0.0
        clip_pass = 0
        details = {}
        for pid in sorted(r_pts.keys()):
            total_pts += 1
            val = s_pts[pid]
            if not isinstance(val, list) or len(val) != 2 or not all(is_strict_finite_num(v) for v in val):
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}.{pid}: must be [x, y] finite numbers'}
            px, py = float(val[0]), float(val[1])
            if not (0.0 <= px < IMG_W and 0.0 <= py < IMG_H):
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}.{pid}: coordinates out of image bounds'}
            rx, ry = float(r_pts[pid][0]), float(r_pts[pid][1])
            err = math.hypot(px - rx, py - ry)
            ok = (err <= tol_px)
            if ok:
                passed_pts += 1
                clip_pass += 1
            else:
                clip_ok = False
            max_err = max(max_err, err)
            clip_max = max(clip_max, err)
            details[pid] = {'dist_px': round(err, 3), 'pass': ok}

        if clip_ok:
            clips_passed += 1
        per_clip[cid] = {
            'pass': clip_ok,
            'passed': clip_pass,
            'total': len(r_pts),
            'max_err_px': round(clip_max, 3),
            'points': details,
        }

    reward = 1 if passed_pts == total_pts else 0
    return reward, {
        'reward': reward,
        'valid': True,
        'clips_passed': clips_passed,
        'clips_total': len(ref_clips),
        'points_passed': passed_pts,
        'points_total': total_pts,
        'max_err_px': round(max_err, 3),
        'per_clip': per_clip,
    }


def main():
    if len(sys.argv) != 4:
        print('Usage: evaluate.py <answer.json> <reward.txt> <report.json>', file=sys.stderr)
        sys.exit(2)
    ans_p, rew_p, rep_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    gt_p = Path(__file__).resolve().parent / 'gt.json'
    rew_p.parent.mkdir(parents=True, exist_ok=True)
    rep_p.parent.mkdir(parents=True, exist_ok=True)
    try:
        reward, report = grade(ans_p, gt_p)
    except Exception as exc:
        reward, report = 0, {'reward': 0, 'valid': False, 'error': f'Unexpected verifier error: {exc}'}
    rew_p.write_text(f'{reward}\n', encoding='utf-8')
    rep_p.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    sys.exit(0)


if __name__ == '__main__':
    main()
