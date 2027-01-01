#!/usr/bin/env python3
"""Strict binary shift- and DC-offset-invariant SNR verifier for med-ecg-damaged-001."""
import json
import math
import sys
from pathlib import Path
import numpy as np

MAX_BYTES = 1048576
LEAD_LENS = {"I": 125, "II": 500, "V1": 125, "V5": 125}
MAX_LAG = 10
LAG_STEP = 0.1
MIN_LEAD_SNR_DB = 7.0
MIN_REC_SNR_DB = 12.0
MIN_MEAN_SNR_DB = 16.5
CAP_SNR_DB = 60.0


def write_result(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def parse_no_dups(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        out[k] = v
    return out


def build_lag_table(n: int) -> list[tuple[float, int, int, int | None, np.ndarray | None]]:
    """Precompute overlap indices and exact sinc interpolation kernels for length n."""
    lags = np.round(np.arange(-MAX_LAG, MAX_LAG + LAG_STEP * 0.5, LAG_STEP), 1)
    idx_all = np.arange(n, dtype=np.float64)
    table = []
    for lag in lags:
        lag_f = float(lag)
        i_start = max(0, int(math.ceil(-lag_f)))
        i_end = min(n - 1, int(math.floor(n - 1 - lag_f)))
        if abs(lag_f - round(lag_f)) < 1e-9:
            table.append((lag_f, i_start, i_end, int(round(lag_f)), None))
        else:
            t = np.arange(i_start, i_end + 1, dtype=np.float64) + lag_f
            kernel = np.sinc(t[:, None] - idx_all[None, :])
            table.append((lag_f, i_start, i_end, None, kernel))
    return table


def aligned_lead_energies(pred: np.ndarray, gt: np.ndarray, lag_table: list) -> tuple[float, float, float]:
    centered_pred = pred - np.mean(pred)
    best_snr = -1e18
    best_ps, best_pe, best_lag = 0.0, 1.0, 0.0
    for lag_f, i_start, i_end, ilag, kernel in lag_table:
        g_sl = gt[i_start:i_end + 1]
        if ilag is not None:
            p_sl = pred[i_start + ilag:i_end + 1 + ilag]
        else:
            p_sl = kernel @ centered_pred
        offset = float(np.mean(g_sl - p_sl))
        p_adj = p_sl + offset
        ps = float(np.sum((g_sl - float(np.mean(g_sl))) ** 2))
        pe = float(np.sum((g_sl - p_adj) ** 2))
        snr = ps / max(pe, 1e-12)
        if snr > best_snr:
            best_snr, best_ps, best_pe, best_lag = snr, ps, pe, lag_f
    return best_ps, best_pe, best_lag


def main() -> int:
    answer_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/workspace/answer.json")
    gt_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent / "ground_truth.json"
    reward_path = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("/logs/verifier/reward.txt")
    report_path = Path(sys.argv[4]) if len(sys.argv) > 4 else Path("/logs/verifier/report.json")

    def fail(reason: str, extra: dict | None = None) -> int:
        rep = {"status": reason, "reward": 0}
        if extra:
            rep.update(extra)
        write_result(reward_path, report_path, 0, rep)
        print(f"FAIL: {reason}")
        return 0

    gt = json.loads(gt_path.read_text(encoding="utf-8"))["signals"]
    expected_keys = set(gt.keys())

    if not answer_path.exists():
        return fail("missing_answer")
    if answer_path.is_symlink() or not answer_path.is_file():
        return fail("invalid_answer_file_type")
    try:
        fsize = answer_path.stat().st_size
    except OSError as e:
        return fail("stat_error", {"error": str(e)})
    if fsize > MAX_BYTES:
        return fail("answer_too_large", {"bytes": fsize})
    try:
        raw = answer_path.read_bytes()
    except OSError as e:
        return fail("read_error", {"error": str(e)})
    if len(raw) > MAX_BYTES:
        return fail("answer_too_large", {"bytes": len(raw)})
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=parse_no_dups)
    except Exception as e:
        return fail("invalid_json", {"error": str(e)})

    if not isinstance(data, dict) or set(data.keys()) != {"signals"}:
        return fail("invalid_top_level_schema")
    sigs = data["signals"]
    if not isinstance(sigs, dict) or set(sigs.keys()) != expected_keys:
        return fail("invalid_record_keys")

    lag_tables = {n: build_lag_table(n) for n in set(LEAD_LENS.values())}

    per_record = {}
    rec_snrs = []
    all_lead_snrs = []
    for eid in sorted(expected_keys):
        rec = sigs[eid]
        if not isinstance(rec, dict) or set(rec.keys()) != set(LEAD_LENS.keys()):
            return fail("invalid_lead_keys", {"record": eid})
        tot_ps = 0.0
        tot_pe = 0.0
        lead_db = {}
        lead_raw_snrs = []
        lead_lags = {}
        for lead, exp_len in LEAD_LENS.items():
            arr = rec[lead]
            if not isinstance(arr, list) or len(arr) != exp_len:
                return fail("invalid_lead_length", {"record": eid, "lead": lead})
            for v in arr:
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    return fail("invalid_sample_value", {"record": eid, "lead": lead})
                if isinstance(v, float) and not math.isfinite(v):
                    return fail("invalid_sample_value", {"record": eid, "lead": lead})
                if abs(v) > 50:
                    return fail("sample_out_of_range", {"record": eid, "lead": lead})
            ps, pe, lag = aligned_lead_energies(
                np.asarray(arr, dtype=np.float64),
                np.asarray(gt[eid][lead], dtype=np.float64),
                lag_tables[exp_len],
            )
            tot_ps += ps
            tot_pe += pe
            l_snr = 10.0 * math.log10(max(ps, 1e-12) / max(pe, 1e-12)) if pe > 1e-12 else CAP_SNR_DB
            l_snr = min(l_snr, CAP_SNR_DB)
            all_lead_snrs.append(l_snr)
            lead_raw_snrs.append(l_snr)
            lead_db[lead] = round(l_snr, 2)
            lead_lags[lead] = lag
        rec_snr = 10.0 * math.log10(max(tot_ps, 1e-12) / max(tot_pe, 1e-12)) if tot_pe > 1e-12 else CAP_SNR_DB
        rec_snr = min(rec_snr, CAP_SNR_DB)
        rec_snrs.append(rec_snr)
        rec_min_lead = min(lead_raw_snrs)
        per_record[eid] = {
            "pooled_snr_db": round(rec_snr, 3),
            "lead_snr_db": lead_db,
            "lead_lag_samples": lead_lags,
            "passed": (rec_snr >= MIN_REC_SNR_DB) and (rec_min_lead >= MIN_LEAD_SNR_DB),
        }

    min_snr = min(rec_snrs)
    mean_snr = sum(rec_snrs) / len(rec_snrs)
    min_lead_snr = min(all_lead_snrs)
    passed = (min_lead_snr >= MIN_LEAD_SNR_DB) and (min_snr >= MIN_REC_SNR_DB) and (mean_snr >= MIN_MEAN_SNR_DB)
    reward = 1 if passed else 0
    write_result(
        reward_path,
        report_path,
        reward,
        {
            "status": "ok" if passed else "snr_below_threshold",
            "reward": reward,
            "mean_snr_db": round(mean_snr, 3),
            "min_snr_db": round(min_snr, 3),
            "min_lead_snr_db": round(min_lead_snr, 3),
            "passed_records": sum(1 for r in per_record.values() if r["passed"]),
            "total_records": len(rec_snrs),
            "per_record": per_record,
        },
    )
    print(f"RESULT reward={reward} mean_snr_db={mean_snr:.2f} min_snr_db={min_snr:.2f} min_lead_snr_db={min_lead_snr:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
