#!/usr/bin/env python3
"""Adversarial fuzz test suite (60+ cases) for tests/evaluate.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def _run_case(name: str, payload_bytes: bytes | None, expected_reward: int, expect_valid: bool | None = None) -> None:
    with tempfile.TemporaryDirectory() as ws_str, tempfile.TemporaryDirectory() as log_str:
        ws = Path(ws_str)
        log = Path(log_str)
        if payload_bytes is not None:
            (ws / "answer.json").write_bytes(payload_bytes)
        env = {
            "PATH": "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin",
            "VLE_WORKSPACE_DIR": str(ws),
            "VLE_LOG_DIR": str(log),
            "VLE_PYTHON": sys.executable,
        }
        proc = subprocess.run(["bash", str(TEST_SH)], env=env, capture_output=True, text=True, timeout=15)
        assert proc.returncode == 0, f"[{name}] exit={proc.returncode} stderr={proc.stderr}"
        reward = int((log / "reward.txt").read_text(encoding="utf-8").strip())
        report = json.loads((log / "report.json").read_text(encoding="utf-8"))
        assert reward == expected_reward, f"[{name}] expected reward={expected_reward}, got {reward} ({report})"
        assert report["reward"] == expected_reward, f"[{name}] report.reward mismatch: {report}"
        if expect_valid is not None:
            assert report["valid_submission"] is expect_valid, f"[{name}] valid_submission mismatch: {report}"


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))["matches"]
    vids = sorted(gt.keys())
    all_audios = [f"audio_{chr(ord('A') + i)}.wav" for i in range(24)]
    decoys = [a for a in all_audios if a not in gt.values()]
    good_raw = json.dumps({"matches": gt}).encode("utf-8")

    # 1. Positive exact-match cases
    _run_case("exact_gt", good_raw, 1, True)
    _run_case("exact_gt_reordered_keys", json.dumps({"matches": {k: gt[k] for k in reversed(vids)}}).encode(), 1, True)
    _run_case("exact_gt_pretty_newlines", (json.dumps({"matches": gt}, indent=4) + "\n\n").encode(), 1, True)

    # 2. Single-item swap and decoy substitution errors (8 + 8 = 16)
    for i, vid in enumerate(vids):
        bad = dict(gt)
        other = vids[(i + 1) % len(vids)]
        bad[vid], bad[other] = bad[other], bad[vid]
        _run_case(f"swap_{vid}", json.dumps({"matches": bad}).encode(), 0, True)
    for i, vid in enumerate(vids):
        bad = dict(gt)
        bad[vid] = decoys[i]
        _run_case(f"decoy_{vid}", json.dumps({"matches": bad}).encode(), 0, True)

    # 3. Duplicate audio assignment (non-injective)
    dup = dict(gt)
    dup[vids[1]] = dup[vids[0]]
    _run_case("dup_audio_val", json.dumps({"matches": dup}).encode(), 0, False)
    _run_case("all_same_audio", json.dumps({"matches": {v: "audio_A.wav" for v in vids}}).encode(), 0, False)

    # 4. File-level and encoding defects
    _run_case("missing_file", None, 0, False)
    _run_case("empty_file", b"", 0, False)
    _run_case("whitespace_only", b"   \n\t  ", 0, False)
    _run_case("bom_prefix", b"\xef\xbb\xbf" + good_raw, 0, False)
    _run_case("invalid_utf8", b"\xff\xfe\x00\x01", 0, False)
    _run_case("nul_byte", good_raw + b"\x00", 0, False)
    _run_case("truncated_json", good_raw[:25], 0, False)
    _run_case("trailing_garbage", good_raw + b" trailing", 0, False)
    _run_case("too_large", b" " * 1_100_000 + good_raw, 0, False)
    _run_case("non_json_text", b"video_01.mp4 -> audio_A.wav", 0, False)
    _run_case("unpaired_surrogate", b'{"matches": {"video_01.mp4": "\\ud800"}}', 0, False)

    # 5. Root & schema shape violations
    for name, obj in [
        ("root_list", [gt]),
        ("root_str", "matches"),
        ("root_int", 42),
        ("root_null", None),
        ("root_bool", True),
        ("empty_obj", {}),
        ("wrong_root_key", {"mapping": gt}),
        ("extra_root_key", {"matches": gt, "extra": 1}),
        ("matches_null", {"matches": None}),
        ("matches_list", {"matches": list(gt.items())}),
        ("matches_str", {"matches": "audio_A.wav"}),
        ("matches_empty", {"matches": {}}),
        ("flat_mapping", gt),
    ]:
        _run_case(name, json.dumps(obj).encode(), 0, False)

    # 6. Duplicate keys, whitespace collisions, and non-standard constants
    dup_root = '{"matches": ' + json.dumps(gt) + ', "matches": ' + json.dumps(gt) + "}"
    _run_case("dup_root_key", dup_root.encode(), 0, False)
    items = [f'"{v}": "{gt[v]}"' for v in vids]
    dup_inner = '{"matches": {' + ", ".join([items[0], f'"{vids[0]}": "{decoys[0]}"'] + items[1:]) + "}}"
    _run_case("dup_inner_key_wrong_first", dup_inner.encode(), 0, False)
    dup_inner2 = '{"matches": {' + ", ".join([f'"{vids[0]}": "{decoys[0]}"', items[0]] + items[1:]) + "}}"
    _run_case("dup_inner_key_right_last", dup_inner2.encode(), 0, False)
    ws_key = dict(gt)
    ws_key[f" {vids[0]}"] = ws_key.pop(vids[0])
    _run_case("ws_padded_key", json.dumps({"matches": ws_key}).encode(), 0, False)
    ws_coll = '{"matches": {' + ", ".join([f'" {vids[0]} ": "{gt[vids[0]]}"'] + items) + "}}"
    _run_case("ws_colliding_key", ws_coll.encode(), 0, False)
    for tok in ("NaN", "Infinity", "-Infinity"):
        _run_case(f"const_{tok}", ('{"matches": ' + json.dumps(gt) + f', "x": {tok}' + "}").encode(), 0, False)
        bad_const = '{"matches": {"' + vids[0] + f'": {tok}, ' + ", ".join(items[1:]) + "}}"
        _run_case(f"val_const_{tok}", bad_const.encode(), 0, False)

    # 7. Missing / extra video keys & bad audio labels / wrong types
    miss = dict(gt)
    miss.pop(vids[0])
    _run_case("missing_video_key", json.dumps({"matches": miss}).encode(), 0, False)
    ext = dict(gt)
    ext["video_09.mp4"] = decoys[0]
    _run_case("extra_video_key", json.dumps({"matches": ext}).encode(), 0, False)
    no_ext_key = {k.replace(".mp4", ""): v for k, v in gt.items()}
    _run_case("video_key_no_ext", json.dumps({"matches": no_ext_key}).encode(), 0, False)
    for name, bad_val in [
        ("val_int", 0),
        ("val_float", 1.5),
        ("val_null", None),
        ("val_bool", True),
        ("val_list", ["audio_A.wav"]),
        ("val_dict", {"file": "audio_A.wav"}),
        ("val_empty", ""),
        ("val_no_ext", gt[vids[0]].replace(".wav", "")),
        ("val_lowercase", gt[vids[0]].lower()),
        ("val_padded", f" {gt[vids[0]]} "),
        ("val_out_of_range", "audio_Y.wav"),
        ("val_path_prefix", f"/workspace/{gt[vids[0]]}"),
        ("val_video_name", vids[0]),
    ]:
        bad = dict(gt)
        bad[vids[0]] = bad_val
        _run_case(name, json.dumps({"matches": bad}).encode(), 0, False)

    # 8. All-decoys valid bijection format (scores 0, valid_submission=True)
    all_dec = {vids[i]: decoys[i] for i in range(8)}
    _run_case("all_decoys", json.dumps({"matches": all_dec}).encode(), 0, True)

    total = 3 + 16 + 2 + 11 + 13 + 11 + 16 + 1
    print(f"PASS: all {total} verifier fuzz tests succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
