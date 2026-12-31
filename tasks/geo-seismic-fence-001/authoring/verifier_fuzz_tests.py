#!/usr/bin/env python3
"""Verifier fuzz & boundary test suite (60 cases) for geo-seismic-fence-001."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_case(name: str, payload: bytes | None, expected_reward: int, expected_valid: bool | None = None) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "logs"
        ws.mkdir()
        lg.mkdir()
        if payload is not None:
            (ws / "answer.json").write_bytes(payload)
        proc = subprocess.run(
            ["bash", str(TEST_SH)],
            env={
                "PATH": "/usr/bin:/bin:/usr/local/bin",
                "VLE_WORKSPACE_DIR": str(ws),
                "VLE_LOG_DIR": str(lg),
                "VLE_PYTHON": sys.executable,
            },
            capture_output=True,
            text=True,
            timeout=15,
        )
        if proc.returncode != 0:
            return False, f"{name}: non-zero exit {proc.returncode}: {proc.stderr}"
        if (lg / "reward.json").exists():
            return False, f"{name}: reward.json must not exist"
        rf = lg / "reward.txt"
        repf = lg / "report.json"
        if not rf.is_file() or not repf.is_file():
            return False, f"{name}: missing reward.txt or report.json"
        got_r = rf.read_text(encoding="utf-8").strip()
        if got_r != str(expected_reward):
            return False, f"{name}: expected reward {expected_reward}, got {got_r}"
        rep = json.loads(repf.read_text(encoding="utf-8"))
        if rep.get("reward") != expected_reward:
            return False, f"{name}: report reward mismatch {rep}"
        if expected_valid is not None and rep.get("valid_submission") != expected_valid:
            return False, f"{name}: expected valid={expected_valid}, got {rep}"
        return True, f"PASS {name}"


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    gt_map: dict[str, str] = gt["mapping"]
    cands: list[str] = gt["candidates"]
    fences: list[str] = gt["fences"]
    unused = [c for c in cands if c not in gt_map.values()]

    def jbytes(obj: object) -> bytes:
        return json.dumps(obj).encode("utf-8")

    cases: list[tuple[str, bytes | None, int, bool | None]] = [
        ("exact_gt", jbytes(gt_map), 1, True),
        ("exact_gt_reversed_key_order", jbytes(dict(reversed(list(gt_map.items())))), 1, True),
        ("exact_gt_pretty_newlines", (json.dumps(gt_map, indent=4) + "\n").encode("utf-8"), 1, True),
        ("exact_gt_unicode_escaped_key", b'{"fence_01": "' + gt_map["fence_01"].encode() + b'", ' + b", ".join(f'"{k}": "{v}"'.encode() for k, v in list(gt_map.items())[1:]) + b"}", 1, True),
        ("missing_file", None, 0, False),
        ("empty_file", b"", 0, False),
        ("whitespace_only", b"   \n\t\r\n  ", 0, False),
        ("utf8_bom_valid_gt", b"\xef\xbb\xbf" + jbytes(gt_map), 0, False),
        ("invalid_utf8", b"\xff\xfe\x00\x01", 0, False),
        ("truncated_json", b'{"fence_01": "slice_A"', 0, False),
        ("trailing_comma", b'{"fence_01": "slice_A",}', 0, False),
        ("single_quotes", str(gt_map).replace('"', "'").encode("utf-8"), 0, False),
        ("markdown_fenced_json", b"```json\n" + jbytes(gt_map) + b"\n```", 0, False),
        ("root_null", b"null", 0, False),
        ("root_int", b"1", 0, False),
        ("root_float", b"1.0", 0, False),
        ("root_bool_true", b"true", 0, False),
        ("root_string", b'"fence_01"', 0, False),
        ("root_list", jbytes(list(gt_map.values())), 0, False),
        ("root_empty_obj", b"{}", 0, False),
        ("json_nan_val", b'{"fence_01": NaN}', 0, False),
        ("json_inf_val", b'{"fence_01": Infinity}', 0, False),
        ("json_neginf_val", b'{"fence_01": -Infinity}', 0, False),
        ("json_1e999_val", b'{"fence_01": 1e999}', 0, False),
        ("duplicate_key_same_val", ('{"fence_01":"' + gt_map["fence_01"] + '",' + json.dumps(gt_map)[1:]).encode("utf-8"), 0, False),
        ("duplicate_key_wrong_then_right", ('{"fence_01":"slice_A",' + json.dumps(gt_map)[1:]).encode("utf-8"), 0, False),
        ("whitespace_padded_key", jbytes({(" " + k if k == "fence_01" else k): v for k, v in gt_map.items()}), 0, False),
        ("trailing_space_key", jbytes({(k + " " if k == "fence_02" else k): v for k, v in gt_map.items()}), 0, False),
        ("whitespace_colliding_keys", ('{"fence_01 ":"slice_A",' + json.dumps(gt_map)[1:]).encode("utf-8"), 0, False),
        ("newline_in_key", jbytes({(k + "\n" if k == "fence_03" else k): v for k, v in gt_map.items()}), 0, False),
        ("missing_one_key", jbytes({k: v for k, v in gt_map.items() if k != "fence_12"}), 0, False),
        ("missing_six_keys", jbytes({k: v for k, v in list(gt_map.items())[:6]}), 0, False),
        ("extra_key", jbytes({**gt_map, "fence_13": unused[0]}), 0, False),
        ("extra_empty_key", jbytes({**gt_map, "": unused[0]}), 0, False),
        ("extra_comment_key", jbytes({**gt_map, "_note": "test"}), 0, False),
        ("key_wrong_case", jbytes({("Fence_01" if k == "fence_01" else k): v for k, v in gt_map.items()}), 0, False),
        ("key_no_zero_pad", jbytes({("fence_1" if k == "fence_01" else k): v for k, v in gt_map.items()}), 0, False),
        ("val_non_string_int", jbytes({**gt_map, "fence_01": 1}), 0, False),
        ("val_non_string_float", jbytes({**gt_map, "fence_01": 1.5}), 0, False),
        ("val_non_string_bool", jbytes({**gt_map, "fence_01": True}), 0, False),
        ("val_non_string_null", jbytes({**gt_map, "fence_01": None}), 0, False),
        ("val_non_string_list", jbytes({**gt_map, "fence_01": [gt_map["fence_01"]]}), 0, False),
        ("val_non_string_dict", jbytes({**gt_map, "fence_01": {"id": gt_map["fence_01"]}}), 0, False),
        ("val_leading_space", jbytes({**gt_map, "fence_01": " " + gt_map["fence_01"]}), 0, False),
        ("val_trailing_space", jbytes({**gt_map, "fence_01": gt_map["fence_01"] + " "}), 0, False),
        ("val_png_suffix", jbytes({**gt_map, "fence_01": gt_map["fence_01"] + ".png"}), 0, False),
        ("val_workspace_path", jbytes({**gt_map, "fence_01": "/workspace/" + gt_map["fence_01"] + ".png"}), 0, False),
        ("val_lowercase", jbytes({**gt_map, "fence_01": gt_map["fence_01"].lower()}), 0, False),
        ("val_only_letter", jbytes({**gt_map, "fence_01": gt_map["fence_01"][-1]}), 0, False),
        ("val_out_of_range_Y", jbytes({**gt_map, "fence_01": "slice_Y"}), 0, False),
        ("val_empty_string", jbytes({**gt_map, "fence_01": ""}), 0, False),
        ("non_injective_dup_cand", jbytes({**gt_map, "fence_01": gt_map["fence_02"]}), 0, False),
        ("all_same_cand", jbytes({k: gt_map["fence_01"] for k in fences}), 0, False),
        ("11_of_12_swap_to_unused", jbytes({**gt_map, "fence_01": unused[0]}), 0, True),
        ("10_of_12_swap_pair", jbytes({**gt_map, "fence_01": gt_map["fence_02"], "fence_02": gt_map["fence_01"]}), 0, True),
        ("0_of_12_all_decoys", jbytes({k: unused[i] for i, k in enumerate(fences)}), 0, True),
        ("all_12_shifted_by_1", jbytes({fences[i]: gt_map[fences[(i + 1) % len(fences)]] for i in range(len(fences))}), 0, True),
        ("non_dict_nested_garbage", b'{"a": ' * 200 + b"1" + b"}" * 200, 0, False),
        ("unicode_fullwidth_key", jbytes({("\uff46ence_01" if k == "fence_01" else k): v for k, v in gt_map.items()}), 0, False),
        ("zero_width_space_val", jbytes({**gt_map, "fence_01": gt_map["fence_01"] + "\u200b"}), 0, False),
    ]

    passed = 0
    for name, payload, exp_r, exp_v in cases:
        ok, msg = run_case(name, payload, exp_r, exp_v)
        if not ok:
            print(f"FAIL: {msg}")
            return 1
        passed += 1
    print(f"ALL {passed}/{len(cases)} verifier fuzz tests PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
