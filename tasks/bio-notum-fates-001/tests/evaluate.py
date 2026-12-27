"""Offline deterministic verifier for `bio-notum-fates-001`.

Enforces strict JSON parsing (duplicate/whitespace-colliding key rejection,
NaN/Infinity rejection, symlink/oversize/bad-UTF8/bool-as-int/float-as-int guards),
exact bijection over C01..C32, exact 3-way fate classification, and exact
unrounded inclusive bounds on timing, division angle (mod 180), and coordinates.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

MAX_BYTES = 1_048_576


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


def is_strict_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def is_strict_finite_num(v: object) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    return math.isfinite(float(v))


def is_valid_xy(v: object) -> bool:
    return isinstance(v, list) and len(v) == 2 and all(is_strict_finite_num(x) for x in v)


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
    ref_cells: dict[str, dict] = gt['cells']
    n_frames = int(gt['n_frames'])
    tols = gt['tolerances']
    tol_df = int(tols['divide_frame'])
    tol_ang = float(tols['division_angle_deg'])
    tol_ef = int(tols['extrude_frame'])
    tol_exy = float(tols['extrude_xy_px'])
    tol_fxy = float(tols['final_xy_px'])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {'reward': 0, 'valid': False, 'error': str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {'cells'}:
        return 0, {'reward': 0, 'valid': False, 'error': 'Top-level JSON must be an object with only the "cells" key'}

    sub_cells = sub['cells']
    if not isinstance(sub_cells, dict):
        return 0, {'reward': 0, 'valid': False, 'error': '"cells" must be a JSON object'}

    ref_keys = set(ref_cells.keys())
    sub_keys = set(sub_cells.keys())
    if sub_keys != ref_keys:
        return 0, {
            'reward': 0,
            'valid': False,
            'error': f'Cell key mismatch (missing={sorted(ref_keys - sub_keys)}, extra={sorted(sub_keys - ref_keys)})',
        }

    req_fields = {'fate', 'event_frame', 'division_angle_deg', 'event_xy', 'final_xy'}
    per_cell = {}
    passed = 0
    fate_correct = 0
    max_div_dt = 0
    max_div_da = 0.0
    max_ext_dt = 0
    max_ext_dpx = 0.0
    max_per_dpx = 0.0

    for cid in sorted(ref_keys):
        r = ref_cells[cid]
        s = sub_cells[cid]
        if not isinstance(s, dict) or set(s.keys()) != req_fields:
            return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: must have exact keys {sorted(req_fields)}'}
        fate = s['fate']
        if fate not in ('divide', 'extrude', 'persist'):
            return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: invalid fate {fate!r}'}

        if fate == 'divide':
            if not is_strict_int(s['event_frame']) or not (1 <= s['event_frame'] <= n_frames - 1):
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: event_frame must be an integer in 1..{n_frames - 1}'}
            if not is_strict_finite_num(s['division_angle_deg']) or not (0.0 <= float(s['division_angle_deg']) < 180.0):
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: division_angle_deg must be in [0, 180)'}
            if s['event_xy'] is not None or s['final_xy'] is not None:
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: event_xy and final_xy must be null when fate="divide"'}
        elif fate == 'extrude':
            if not is_strict_int(s['event_frame']) or not (1 <= s['event_frame'] <= n_frames - 1):
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: event_frame must be an integer in 1..{n_frames - 1}'}
            if not is_valid_xy(s['event_xy']):
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: event_xy must be [x, y] finite numbers when fate="extrude"'}
            if s['division_angle_deg'] is not None or s['final_xy'] is not None:
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: division_angle_deg and final_xy must be null when fate="extrude"'}
        else:
            if not is_valid_xy(s['final_xy']):
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: final_xy must be [x, y] finite numbers when fate="persist"'}
            if s['event_frame'] is not None or s['division_angle_deg'] is not None or s['event_xy'] is not None:
                return 0, {'reward': 0, 'valid': False, 'error': f'{cid}: event_frame, division_angle_deg, and event_xy must be null when fate="persist"'}

        fate_ok = (fate == r['fate'])
        if fate_ok:
            fate_correct += 1
        else:
            per_cell[cid] = {'pass': False, 'fate_ok': False, 'pred_fate': fate, 'ref_fate': r['fate']}
            continue

        if r['fate'] == 'divide':
            dt = abs(int(s['event_frame']) - int(r['event_frame']))
            raw_da = abs(float(s['division_angle_deg']) - float(r['division_angle_deg'])) % 180.0
            da = min(raw_da, 180.0 - raw_da)
            ok = (dt <= tol_df) and (da <= tol_ang)
            max_div_dt = max(max_div_dt, dt)
            max_div_da = max(max_div_da, da)
            per_cell[cid] = {'pass': ok, 'fate_ok': True, 'dt': dt, 'da_deg': round(da, 3)}
        elif r['fate'] == 'extrude':
            dt = abs(int(s['event_frame']) - int(r['event_frame']))
            dpx = math.hypot(float(s['event_xy'][0]) - float(r['event_xy'][0]),
                             float(s['event_xy'][1]) - float(r['event_xy'][1]))
            ok = (dt <= tol_ef) and (dpx <= tol_exy)
            max_ext_dt = max(max_ext_dt, dt)
            max_ext_dpx = max(max_ext_dpx, dpx)
            per_cell[cid] = {'pass': ok, 'fate_ok': True, 'dt': dt, 'dist_px': round(dpx, 3)}
        else:
            dpx = math.hypot(float(s['final_xy'][0]) - float(r['final_xy'][0]),
                             float(s['final_xy'][1]) - float(r['final_xy'][1]))
            ok = (dpx <= tol_fxy)
            max_per_dpx = max(max_per_dpx, dpx)
            per_cell[cid] = {'pass': ok, 'fate_ok': True, 'dist_px': round(dpx, 3)}

        if ok:
            passed += 1

    reward = 1 if passed == len(ref_keys) else 0
    return reward, {
        'reward': reward,
        'valid': True,
        'cells_passed': passed,
        'cells_total': len(ref_keys),
        'fate_correct': fate_correct,
        'max_div_dt': max_div_dt,
        'max_div_da_deg': round(max_div_da, 3),
        'max_ext_dt': max_ext_dt,
        'max_ext_dpx': round(max_ext_dpx, 3),
        'max_per_dpx': round(max_per_dpx, 3),
        'per_cell': per_cell,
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
