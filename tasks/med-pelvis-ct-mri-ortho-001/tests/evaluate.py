#!/usr/bin/env python3
"""Verifier for med-pelvis-ct-mri-ortho-001 (Harbor 1.4 strict binary orthogonal 3D localization)."""

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

MAX_ABS_COORD = Decimal("1e100")


def strict_object_pairs_hook(pairs):
    obj = {}
    seen_stripped = set()
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        ks = k.strip()
        if ks in seen_stripped:
            raise ValueError(f"Whitespace-colliding JSON key: {k!r}")
        seen_stripped.add(ks)
        obj[k] = v
    return obj


def reject_nonfinite(val: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {val!r}")


def parse_decimal_number(val) -> Decimal | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, Decimal):
        d = val
    elif isinstance(val, (int, float)):
        try:
            d = Decimal(str(val))
        except InvalidOperation:
            return None
    else:
        return None
    if not d.is_finite() or abs(d) > MAX_ABS_COORD:
        return None
    return d


def fail_result(reason: str, reward_path: Path, report_path: Path) -> None:
    report = {
        "task": "med-pelvis-ct-mri-ortho-001",
        "reward": 0,
        "continuous_score": 0.0,
        "pass_count": 0,
        "patient_hits": 0,
        "total_count": 0,
        "is_valid_bijection": False,
        "error": reason,
    }
    reward_path.write_text("0\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print("FAIL:", reason.encode("ascii", "backslashreplace").decode("ascii"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--reward", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()

    gt = json.loads(
        Path(args.gt).read_text(encoding="utf-8"),
        parse_float=Decimal,
        parse_int=Decimal,
    )
    gt_matches = gt["matches"]
    max_row_err = parse_decimal_number(gt["thresholds"]["max_row_err_px"])
    assert max_row_err is not None
    expected_cts = set(gt_matches.keys())
    expected_mris = {v["mri"] for v in gt_matches.values()}
    total = len(expected_cts)

    pred_path = Path(args.pred)
    reward_path = Path(args.reward)
    report_path = Path(args.report)

    if not pred_path.is_file():
        fail_result(f"Prediction file not found: {pred_path}", reward_path, report_path)
        return 0

    try:
        raw_text = pred_path.read_text(encoding="utf-8")
        if not raw_text.strip():
            raise ValueError("Empty prediction file")
        pred = json.loads(
            raw_text,
            object_pairs_hook=strict_object_pairs_hook,
            parse_constant=reject_nonfinite,
            parse_float=Decimal,
            parse_int=Decimal,
        )
    except Exception as exc:
        fail_result(f"Malformed or non-strict JSON in {pred_path}: {exc}", reward_path, report_path)
        return 0

    if not isinstance(pred, dict) or not isinstance(pred.get("matches"), dict):
        fail_result("Top-level JSON must be an object with a 'matches' object.", reward_path, report_path)
        return 0

    pred_matches = pred["matches"]
    if set(pred_matches.keys()) != expected_cts:
        fail_result("Key mismatch in 'matches'.", reward_path, report_path)
        return 0

    provided_mris = []
    per_item = {}
    patient_hits = 0
    pass_count = 0
    y_errs: list[Decimal] = []
    z_errs: list[Decimal] = []

    for cfn in sorted(expected_cts):
        entry = pred_matches[cfn]
        if not isinstance(entry, dict):
            fail_result(f"Entry for {cfn} must be a JSON object.", reward_path, report_path)
            return 0
        for rk in ("mri", "ct_coronal_y", "mri_axial_z"):
            if rk not in entry:
                fail_result(f"Missing field '{rk}' in {cfn}.", reward_path, report_path)
                return 0
        mfn = entry["mri"]
        cy = parse_decimal_number(entry["ct_coronal_y"])
        mz = parse_decimal_number(entry["mri_axial_z"])
        if not isinstance(mfn, str) or mfn not in expected_mris:
            fail_result(f"Invalid mri '{mfn}' in {cfn}.", reward_path, report_path)
            return 0
        if cy is None or mz is None:
            fail_result(f"ct_coronal_y and mri_axial_z in {cfn} must be finite numbers.", reward_path, report_path)
            return 0

        provided_mris.append(mfn)
        g = gt_matches[cfn]
        gy = parse_decimal_number(g["ct_coronal_y"])
        gz = parse_decimal_number(g["mri_axial_z"])
        assert gy is not None and gz is not None

        pat_ok = (mfn == g["mri"])
        ye = abs(cy - gy) if pat_ok else Decimal("999")
        ze = abs(mz - gz) if pat_ok else Decimal("999")
        ok = pat_ok and (ye <= max_row_err) and (ze <= max_row_err)
        if pat_ok:
            patient_hits += 1
            y_errs.append(ye)
            z_errs.append(ze)
        if ok:
            pass_count += 1
        per_item[cfn] = {
            "pass": ok,
            "patient_match": pat_ok,
            "ct_y_err_px": round(float(ye), 2) if pat_ok else None,
            "mri_z_err_px": round(float(ze), 2) if pat_ok else None,
        }

    is_bijection = (len(set(provided_mris)) == total) and (set(provided_mris) == expected_mris)
    reward = 1 if (is_bijection and pass_count == total) else 0
    report = {
        "task": "med-pelvis-ct-mri-ortho-001",
        "reward": reward,
        "continuous_score": round(pass_count / total, 4) if total else 0.0,
        "pass_count": pass_count,
        "patient_hits": patient_hits,
        "total_count": total,
        "is_valid_bijection": is_bijection,
        "mean_ct_y_err_px": round(float(sum(y_errs) / len(y_errs)), 2) if y_errs else None,
        "mean_mri_z_err_px": round(float(sum(z_errs) / len(z_errs)), 2) if z_errs else None,
        "thresholds": {"max_row_err_px": float(max_row_err)},
        "per_item": per_item,
    }
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(f"pass={pass_count}/{total} patient_hits={patient_hits}/{total} bijection={is_bijection} -> reward={reward}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
