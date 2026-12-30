#!/usr/bin/env python3
"""75+ strict verifier fuzz tests for bio-fpm-pupil-001."""

from __future__ import annotations

import copy
import json
import subprocess
import tempfile
from pathlib import Path

TASK_ROOT = Path(__file__).resolve().parent.parent
TEST_SH = TASK_ROOT / "tests" / "test.sh"
GT_DOC = json.loads((TASK_ROOT / "tests" / "gt.json").read_text(encoding="utf-8"))
TOL_C = float(GT_DOC["tolerance_rad"])
TOL_TH = float(GT_DOC["tolerance_theta_deg"])


def make_gold() -> dict:
    return {
        "slides": {
            sid: {
                "zernike_rad": [float(v) for v in obj["zernike_rad"]],
                "theta_deg": float(obj["theta_deg"]),
            }
            for sid, obj in GT_DOC["slides"].items()
        }
    }


def run_raw(payload_bytes: bytes | None, label: str, expected_reward: int, expected_valid: bool | None = None) -> None:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "lg"
        ws.mkdir()
        if payload_bytes is not None:
            (ws / "answer.json").write_bytes(payload_bytes)
        proc = subprocess.run(
            ["bash", str(TEST_SH)],
            env={
                "PATH": "/usr/bin:/bin:/usr/local/bin",
                "VLE_WORKSPACE_DIR": str(ws),
                "VLE_LOG_DIR": str(lg),
                "PYTHONDONTWRITEBYTECODE": "1",
            },
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc.returncode == 0, f"[{label}] non-zero exit {proc.returncode}: {proc.stderr}"
        assert not (lg / "reward.json").exists(), f"[{label}] must not write reward.json"
        rf = lg / "reward.txt"
        assert rf.is_file(), f"[{label}] missing reward.txt"
        rew = int(rf.read_text(encoding="utf-8").strip())
        assert rew == expected_reward, f"[{label}] expected reward={expected_reward}, got {rew}"
        rep = json.loads((lg / "report.json").read_text(encoding="utf-8"))
        assert rep["reward"] == expected_reward, f"[{label}] report reward mismatch"
        if expected_valid is not None:
            assert rep["valid_submission"] is expected_valid, (
                f"[{label}] expected valid={expected_valid}, got {rep['valid_submission']} ({rep.get('error')})"
            )


def main() -> None:
    gold = make_gold()
    n = 0

    def case(label: str, raw: bytes | None, exp_r: int, exp_v: bool | None = None) -> None:
        nonlocal n
        run_raw(raw, label, exp_r, exp_v)
        n += 1

    # Valid exact & inclusive boundaries
    case("gold_exact", json.dumps(gold).encode(), 1, True)
    for idx, sid in enumerate(sorted(gold["slides"])):
        b = copy.deepcopy(gold)
        sign = 1.0 if idx % 2 == 0 else -1.0
        b["slides"][sid]["zernike_rad"][idx] += sign * TOL_C
        b["slides"][sid]["theta_deg"] += (-sign) * TOL_TH
        case(f"boundary_pass_{sid}", json.dumps(b).encode(), 1, True)

    # Just outside Zernike boundary fails
    for sid in sorted(gold["slides"]):
        for mode_i in (0, 5):
            o = copy.deepcopy(gold)
            o["slides"][sid]["zernike_rad"][mode_i] += TOL_C + 1e-4
            case(f"out_tol_c_{sid}_m{mode_i}", json.dumps(o).encode(), 0, True)

    # Just outside theta boundary fails
    for sid in sorted(gold["slides"]):
        o = copy.deepcopy(gold)
        o["slides"][sid]["theta_deg"] += TOL_TH + 1e-3
        case(f"out_tol_th_plus_{sid}", json.dumps(o).encode(), 0, True)
        o2 = copy.deepcopy(gold)
        o2["slides"][sid]["theta_deg"] -= TOL_TH + 1e-3
        case(f"out_tol_th_minus_{sid}", json.dumps(o2).encode(), 0, True)

    # Sign flips fail
    for sid in ("slide_01", "slide_03", "slide_06"):
        s = copy.deepcopy(gold)
        s["slides"][sid]["zernike_rad"][1] *= -1.0
        case(f"sign_flip_c_{sid}", json.dumps(s).encode(), 0, True)
        s2 = copy.deepcopy(gold)
        s2["slides"][sid]["theta_deg"] *= -1.0
        case(f"sign_flip_th_{sid}", json.dumps(s2).encode(), 0, True)

    # Structural / strict JSON attacks
    case("missing_file", None, 0, False)
    case("empty_file", b"", 0, False)
    case("whitespace_only", b"   \n\t ", 0, False)
    case("truncated_json", b'{"slides": {"slide_01":', 0, False)
    case("invalid_utf8", b"\xff\xfe\x00\x01", 0, False)
    case("utf8_bom", b"\xef\xbb\xbf" + json.dumps(gold).encode(), 0, False)
    case("root_null", b"null", 0, False)
    case("root_list", b"[]", 0, False)
    case("root_int", b"1", 0, False)
    case("root_str", b'"slides"', 0, False)
    case("root_bool", b"true", 0, False)

    d = copy.deepcopy(gold)
    d["extra"] = 1
    case("extra_root_key", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    del d["slides"]["slide_06"]
    case("missing_slide", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_07"] = {"zernike_rad": [0.0] * 6, "theta_deg": 0.0}
    case("extra_slide", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01 "] = d["slides"].pop("slide_01")
    case("whitespace_slide_key", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["extra"] = 0
    case("extra_entry_key", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    del d["slides"]["slide_01"]["theta_deg"]
    case("missing_theta_key", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["zernike_rad"] = d["slides"]["slide_01"]["zernike_rad"][:5]
    case("short_vec", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["zernike_rad"].append(0.0)
    case("long_vec", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["zernike_rad"] = {"a": 1}
    case("vec_as_dict", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["zernike_rad"][0] = True
    case("bool_coeff", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["theta_deg"] = True
    case("bool_theta", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["theta_deg"] = "0.0"
    case("str_theta", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["theta_deg"] = None
    case("null_theta", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["zernike_rad"][0] = "2.16"
    case("str_coeff", json.dumps(d).encode(), 0, False)
    d = copy.deepcopy(gold)
    d["slides"]["slide_01"]["zernike_rad"][0] = None
    case("null_coeff", json.dumps(d).encode(), 0, False)

    for tok in ("NaN", "Infinity", "-Infinity"):
        raw = json.dumps(gold).replace("2.16,", f"{tok},", 1)
        case(f"const_c_{tok}", raw.encode(), 0, False)
        raw_t = json.dumps(gold).replace('"theta_deg": ' + str(gold["slides"]["slide_01"]["theta_deg"]), f'"theta_deg": {tok}', 1)
        case(f"const_th_{tok}", raw_t.encode(), 0, False)

    raw_dup_top = '{"slides": null, ' + json.dumps(gold)[1:]
    case("dup_top_key", raw_dup_top.encode(), 0, False)
    raw_dup_slide = json.dumps(gold).replace('"slide_01": {', '"slide_01": null, "slide_01": {', 1)
    case("dup_slide_key", raw_dup_slide.encode(), 0, False)
    raw_dup_field = json.dumps(gold).replace('"theta_deg":', '"theta_deg": null, "theta_deg":', 1)
    case("dup_theta_key", raw_dup_field.encode(), 0, False)
    raw_dup_unicode = '{"\\u0073lides": null, ' + json.dumps(gold)[1:]
    case("dup_unicode_escape", raw_dup_unicode.encode(), 0, False)

    raw_huge_int = json.dumps(gold).replace("2.16,", ("9" * 5000) + ",", 1)
    case("huge_int_5000_digits", raw_huge_int.encode(), 0, False)
    raw_big_int = json.dumps(gold).replace("2.16,", str(10**30) + ",", 1)
    case("big_int_1e30", raw_big_int.encode(), 0, False)
    raw_overflow_float = json.dumps(gold).replace("2.16,", "1e400,", 1)
    case("overflow_float_1e400", raw_overflow_float.encode(), 0, False)
    raw_surrogate = '{"slides": {"\\ud800": {"zernike_rad": [0,0,0,0,0,0], "theta_deg": 0}}}'
    case("unpaired_surrogate_key", raw_surrogate.encode(), 0, False)
    raw_oversize = b" " * (1024 * 1024 + 10) + json.dumps(gold).encode()
    case("oversize_gt_1mb", raw_oversize, 0, False)
    case("root_slides_null", b'{"slides": null}', 0, False)
    case("root_slides_list", b'{"slides": []}', 0, False)
    case(
        "entry_null",
        b'{"slides":{"slide_01":null,"slide_02":null,"slide_03":null,"slide_04":null,"slide_05":null,"slide_06":null}}',
        0,
        False,
    )

    fp_edge = copy.deepcopy(gold)
    fp_edge["slides"]["slide_01"]["zernike_rad"][0] = 2.24
    case("ieee754_exact_2_24", json.dumps(fp_edge).encode(), 1, True)
    fp_edge2 = copy.deepcopy(gold)
    fp_edge2["slides"]["slide_01"]["zernike_rad"][0] = 2.08
    case("ieee754_exact_2_08", json.dumps(fp_edge2).encode(), 1, True)
    case("valid_trailing_whitespace", (json.dumps(gold) + "\n\n").encode(), 1, True)
    case("valid_compact_json", json.dumps(gold, separators=(",", ":")).encode(), 1, True)
    sci_ok = json.dumps(gold).replace("0.108,", "1.08e-1,", 1)
    case("valid_sci_notation", sci_ok.encode(), 1, True)

    print(f"ALL {n} VERIFIER FUZZ TESTS PASSED")


if __name__ == "__main__":
    main()
