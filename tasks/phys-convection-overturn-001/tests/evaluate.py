"""Offline deterministic verifier for `phys-convection-overturn-001`.

Enforces strict JSON parsing (rejecting duplicate/whitespace-colliding keys,
NaN/Infinity, symlinks, oversize files, bad UTF-8, bool-as-int, float-as-int),
exact bijection over run_01..run_13, exact terrace_formed boolean, and exact
unrounded inclusive bounds on initial_ml, overturn_s, and terrace_ml.
"""
from __future__ import annotations

import json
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


def is_strict_nonneg_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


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
    ref_runs: dict[str, dict] = gt['runs']
    tols = gt['tolerances']
    tol_init = int(tols['initial_ml'])
    tol_over = int(tols['overturn_s'])
    tol_terr = int(tols['terrace_ml'])

    try:
        sub = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {'reward': 0, 'valid': False, 'error': str(exc)}

    if not isinstance(sub, dict) or set(sub.keys()) != {'runs'}:
        return 0, {'reward': 0, 'valid': False, 'error': 'Top-level JSON must be an object with only the "runs" key'}

    sub_runs = sub['runs']
    if not isinstance(sub_runs, dict):
        return 0, {'reward': 0, 'valid': False, 'error': '"runs" must be a JSON object'}

    ref_keys = set(ref_runs.keys())
    sub_keys = set(sub_runs.keys())
    if sub_keys != ref_keys:
        return 0, {
            'reward': 0,
            'valid': False,
            'error': f'Run key mismatch (missing={sorted(ref_keys - sub_keys)}, extra={sorted(sub_keys - ref_keys)})',
        }

    req_fields = {'initial_ml', 'overturn_s', 'terrace_formed', 'terrace_ml'}
    per_run = {}
    passed = 0
    max_e_init = 0
    max_e_over = 0
    max_e_terr = 0

    for rid in sorted(ref_keys):
        r = ref_runs[rid]
        s = sub_runs[rid]
        if not isinstance(s, dict) or set(s.keys()) != req_fields:
            return 0, {'reward': 0, 'valid': False, 'error': f'{rid}: must have exact keys {sorted(req_fields)}'}
        if not is_strict_nonneg_int(s['initial_ml']):
            return 0, {'reward': 0, 'valid': False, 'error': f'{rid}: initial_ml must be a non-negative integer'}
        if not is_strict_nonneg_int(s['overturn_s']):
            return 0, {'reward': 0, 'valid': False, 'error': f'{rid}: overturn_s must be a non-negative integer'}
        if not isinstance(s['terrace_formed'], bool):
            return 0, {'reward': 0, 'valid': False, 'error': f'{rid}: terrace_formed must be a boolean'}
        if s['terrace_formed']:
            if not is_strict_nonneg_int(s['terrace_ml']):
                return 0, {'reward': 0, 'valid': False, 'error': f'{rid}: terrace_ml must be a non-negative integer when terrace_formed=true'}
        else:
            if s['terrace_ml'] is not None:
                return 0, {'reward': 0, 'valid': False, 'error': f'{rid}: terrace_ml must be null when terrace_formed=false'}

        e_init = abs(s['initial_ml'] - r['initial_ml'])
        e_over = abs(s['overturn_s'] - r['overturn_s'])
        tf_ok = (s['terrace_formed'] == r['terrace_formed'])
        if tf_ok and r['terrace_formed']:
            e_terr = abs(s['terrace_ml'] - r['terrace_ml'])
            terr_ok = (e_terr <= tol_terr)
            max_e_terr = max(max_e_terr, e_terr)
        elif tf_ok and not r['terrace_formed']:
            e_terr = 0
            terr_ok = True
        else:
            e_terr = None
            terr_ok = False

        max_e_init = max(max_e_init, e_init)
        max_e_over = max(max_e_over, e_over)
        ok = (e_init <= tol_init) and (e_over <= tol_over) and tf_ok and terr_ok
        if ok:
            passed += 1
        per_run[rid] = {
            'pass': ok,
            'd_initial_ml': s['initial_ml'] - r['initial_ml'],
            'd_overturn_s': s['overturn_s'] - r['overturn_s'],
            'terrace_formed_ok': tf_ok,
            'd_terrace_ml': (s['terrace_ml'] - r['terrace_ml']) if (tf_ok and r['terrace_formed']) else None,
        }

    reward = 1 if passed == len(ref_keys) else 0
    return reward, {
        'reward': reward,
        'valid': True,
        'runs_passed': passed,
        'runs_total': len(ref_keys),
        'max_abs_initial_ml_err': max_e_init,
        'max_abs_overturn_s_err': max_e_over,
        'max_abs_terrace_ml_err': max_e_terr,
        'per_run': per_run,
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
