#!/usr/bin/env python3
"""Adversarial edge-case test suite (45 cases + solve.sh E2E) for med-karyotype-gband-001 verifier."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
TEST_SH = TASK_DIR / "tests" / "test.sh"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_verifier(payload: bytes | None, *, make_dir: bool = False) -> tuple[int, str, dict]:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "workspace"
        logs = Path(td) / "logs"
        ws.mkdir()
        logs.mkdir()
        ans = ws / "answer.json"
        if make_dir:
            ans.mkdir()
        elif payload is not None:
            ans.write_bytes(payload)
        env = dict(os.environ)
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(logs)
        env["VLE_PYTHON"] = sys.executable
        proc = subprocess.run(
            ["bash", str(TEST_SH)],
            cwd=str(ws),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert not (logs / "reward.json").exists(), "verifier must NEVER write reward.json"
        reward_txt = (logs / "reward.txt").read_text(encoding="utf-8").strip()
        report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
        return proc.returncode, reward_txt, report


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    gt_bytes = (json.dumps(gt, indent=2) + "\n").encode("utf-8")

    # 1. Exact GT via solve.sh must score 1
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        logs = Path(td) / "logs"
        ws.mkdir(); logs.mkdir()
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(logs), VLE_PYTHON=sys.executable)
        assert subprocess.run(["bash", str(SOLVE_SH)], env=env, check=False).returncode == 0
        assert subprocess.run(["bash", str(TEST_SH)], env=env, check=False).returncode == 0
        assert (logs / "reward.txt").read_text().strip() == "1"
        rep = json.loads((logs / "report.json").read_text())
        assert rep["valid"] is True and rep["correct_probes"] == 60 and rep["perfect_spreads"] == 10

    cases: list[tuple[str, bytes | None, int, bool, bool]] = []
    # Tuple: (name, payload_bytes_or_None, expected_reward, expected_valid, make_dir)

    # Exact valid match
    cases.append(("exact_gt", gt_bytes, 1, True, False))
    # Permuted spread & probe key order (still exact!)
    reordered = {"spreads": {k: dict(reversed(list(v.items()))) for k, v in reversed(list(gt["spreads"].items()))}}
    cases.append(("reordered_keys_valid", json.dumps(reordered).encode(), 1, True, False))

    # Single-probe wrong (59/60 -> reward=0, valid=True)
    one_wrong = copy.deepcopy(gt)
    one_wrong["spreads"]["spread_01"]["P01"] = "10"
    cases.append(("59_of_60_wrong", json.dumps(one_wrong).encode(), 0, True, False))

    # Single-probe wrong sex (X->Y)
    sex_wrong = copy.deepcopy(gt)
    sex_wrong["spreads"]["spread_01"]["P02"] = "Y"
    cases.append(("59_of_60_sex_wrong", json.dumps(sex_wrong).encode(), 0, True, False))

    # Homologous swap within another class
    all_1 = {"spreads": {s: {p: "1" for p in ps} for s, ps in gt["spreads"].items()}}
    cases.append(("all_constant_1", json.dumps(all_1).encode(), 0, True, False))

    # Missing file / empty / whitespace / directory / binary garbage / truncated JSON
    cases.append(("missing_file", None, 0, False, False))
    cases.append(("empty_file", b"", 0, False, False))
    cases.append(("whitespace_only", b"   \n\t  ", 0, False, False))
    cases.append(("answer_is_directory", None, 0, False, True))
    cases.append(("invalid_utf8", b"\xff\xfe\x00\x80", 0, False, False))
    cases.append(("truncated_json", b'{"spreads": {"spread_01": {', 0, False, False))
    cases.append(("trailing_comma_json", b'{"spreads": {},}', 0, False, False))
    cases.append(("plain_text", b"spread_01 P01 = 9", 0, False, False))

    # Wrong root types
    cases.append(("root_null", b"null", 0, False, False))
    cases.append(("root_list", b"[]", 0, False, False))
    cases.append(("root_int", b"1", 0, False, False))
    cases.append(("root_bool", b"true", 0, False, False))
    cases.append(("root_string", b'"spreads"', 0, False, False))

    # Top-level key errors
    cases.append(("empty_root_obj", b"{}", 0, False, False))
    cases.append(("extra_top_key", json.dumps({**gt, "extra": 1}).encode(), 0, False, False))
    cases.append(("wrong_top_key_clips", json.dumps({"clips": gt["spreads"]}).encode(), 0, False, False))
    cases.append(("spreads_not_dict", b'{"spreads": []}', 0, False, False))
    cases.append(("spreads_null", b'{"spreads": null}', 0, False, False))

    # Spread-level key errors
    miss_sp = copy.deepcopy(gt); del miss_sp["spreads"]["spread_10"]
    cases.append(("missing_spread_10", json.dumps(miss_sp).encode(), 0, False, False))
    extra_sp = copy.deepcopy(gt); extra_sp["spreads"]["spread_11"] = copy.deepcopy(gt["spreads"]["spread_01"])
    cases.append(("extra_spread_11", json.dumps(extra_sp).encode(), 0, False, False))
    bad_sp_type = copy.deepcopy(gt); bad_sp_type["spreads"]["spread_01"] = ["9", "X", "13", "22", "7", "5"]
    cases.append(("spread_val_list", json.dumps(bad_sp_type).encode(), 0, False, False))

    # Probe-level key errors
    miss_p = copy.deepcopy(gt); del miss_p["spreads"]["spread_05"]["P06"]
    cases.append(("missing_probe_P06", json.dumps(miss_p).encode(), 0, False, False))
    extra_p = copy.deepcopy(gt); extra_p["spreads"]["spread_05"]["P07"] = "1"
    cases.append(("extra_probe_P07", json.dumps(extra_p).encode(), 0, False, False))

    # Label type / format / value errors
    int_lbl = copy.deepcopy(gt); int_lbl["spreads"]["spread_01"]["P01"] = 9
    cases.append(("integer_label_9", json.dumps(int_lbl).encode(), 0, False, False))
    chr_lbl = copy.deepcopy(gt); chr_lbl["spreads"]["spread_01"]["P01"] = "chr9"
    cases.append(("chr_prefix_label", json.dumps(chr_lbl).encode(), 0, False, False))
    den_lbl = copy.deepcopy(gt); den_lbl["spreads"]["spread_01"]["P01"] = "C9"
    cases.append(("denver_prefix_label", json.dumps(den_lbl).encode(), 0, False, False))
    low_x = copy.deepcopy(gt); low_x["spreads"]["spread_01"]["P02"] = "x"
    cases.append(("lowercase_x", json.dumps(low_x).encode(), 0, False, False))
    ws_lbl = copy.deepcopy(gt); ws_lbl["spreads"]["spread_01"]["P01"] = " 9 "
    cases.append(("whitespace_padded_label", json.dumps(ws_lbl).encode(), 0, False, False))
    zero_lbl = copy.deepcopy(gt); zero_lbl["spreads"]["spread_01"]["P01"] = "0"
    cases.append(("out_of_range_0", json.dumps(zero_lbl).encode(), 0, False, False))
    t23_lbl = copy.deepcopy(gt); t23_lbl["spreads"]["spread_01"]["P01"] = "23"
    cases.append(("out_of_range_23", json.dumps(t23_lbl).encode(), 0, False, False))
    null_lbl = copy.deepcopy(gt); null_lbl["spreads"]["spread_01"]["P01"] = None
    cases.append(("null_label", json.dumps(null_lbl).encode(), 0, False, False))

    # Non-standard JSON numeric constants (NaN / Infinity / -Infinity)
    for const in ("NaN", "Infinity", "-Infinity"):
        raw = json.dumps(gt).replace('"P01": "9"', f'"P01": {const}', 1).encode()
        cases.append((f"non_finite_{const}", raw, 0, False, False))

    # Duplicate keys (top-level, spread-level, probe-level)
    raw_gt = json.dumps(gt)
    dup_top = '{"spreads": null, "spreads": ' + json.dumps(gt["spreads"]) + "}"
    cases.append(("dup_top_key", dup_top.encode(), 0, False, False))
    dup_sp = raw_gt.replace('"spread_01": {', '"spread_01": null, "spread_01": {', 1)
    cases.append(("dup_spread_key", dup_sp.encode(), 0, False, False))
    dup_probe = raw_gt.replace('"P01": "9"', '"P01": "1", "P01": "9"', 1)
    cases.append(("dup_probe_key", dup_probe.encode(), 0, False, False))

    # Whitespace-colliding JSON keys
    ws_top = '{" spreads ": null, "spreads": ' + json.dumps(gt["spreads"]) + "}"
    cases.append(("ws_colliding_top_key", ws_top.encode(), 0, False, False))
    ws_probe = raw_gt.replace('"P01": "9"', '" P01 ": "1", "P01": "9"', 1)
    cases.append(("ws_colliding_probe_key", ws_probe.encode(), 0, False, False))

    # Deep recursion attack
    cases.append(("deep_recursion", (b"[" * 2000) + (b"]" * 2000), 0, False, False))

    passed = 0
    for name, payload, exp_rew, exp_val, mk_dir in cases:
        rc, rew_s, rep = run_verifier(payload, make_dir=mk_dir)
        assert rc == 0, f"[{name}] expected exit=0, got {rc}"
        assert rew_s == str(exp_rew), f"[{name}] expected reward={exp_rew}, got {rew_s!r} (rep={rep})"
        assert rep["valid"] is exp_val, f"[{name}] expected valid={exp_val}, got {rep['valid']}"
        passed += 1

    print(f"ALL {passed}/{len(cases)} adversarial verifier edge-case tests PASSED (plus solve.sh E2E check)!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
