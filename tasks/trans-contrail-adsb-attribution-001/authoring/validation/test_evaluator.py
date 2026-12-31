#!/usr/bin/env python3
"""Unit tests for trans-contrail-adsb-attribution-001 offline verifier (v9)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parents[2]
GT = json.loads((TASK_DIR / "tests/gt.json").read_text(encoding="utf-8"))

spec = importlib.util.spec_from_file_location("vle_eval", TASK_DIR / "tests/evaluate.py")
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def perfect_pred() -> dict:
    return {
        "camera_projection_model": GT["camera_projection_model"],
        "camera_focal_length_px": GT["camera_focal_length_px"],
        "camera_azimuth_offset_deg": GT["camera_azimuth_offset_deg"],
        "camera_principal_point_xy": list(GT["camera_principal_point_xy"]),
        "clock_offset_stn_a_sec": GT["clock_offset_stn_a_sec"],
        "clock_offset_stn_b_sec": GT["clock_offset_stn_b_sec"],
        "anchored_contrail_forming_flights": list(GT["anchored_contrail_forming_flights"]),
        "anchored_non_forming_high_altitude_flights": list(GT["anchored_non_forming_high_altitude_flights"]),
        "anchored_contrail_peak_frames": dict(GT["anchored_contrail_peak_frames"]),
        "anchored_contrail_forming_mean_altitude_ft": GT["anchored_contrail_forming_mean_altitude_ft"],
        "unanchored_entry_time_sec": dict(GT["unanchored_entry_time_sec"]),
        "unanchored_inferred_altitude_ft": dict(GT["unanchored_inferred_altitude_ft"]),
        "late_jet_stream_wind_speed_mps": GT["late_jet_stream_wind_speed_mps"],
        "late_jet_stream_wind_from_radar_azimuth_deg": GT["late_jet_stream_wind_from_radar_azimuth_deg"],
    }


def main() -> None:
    ok, info = mod.evaluate(perfect_pred(), GT)
    assert ok, f"Exact GT should pass: {info}"

    pos_tid = next(k for k, v in GT["unanchored_entry_time_sec"].items() if v is not None)
    dry_tid = next(k for k, v in GT["unanchored_entry_time_sec"].items() if v is None)

    p = perfect_pred()
    p["camera_focal_length_px"] += 3.0
    p["camera_azimuth_offset_deg"] = (GT["camera_azimuth_offset_deg"] - 1.2) % 360.0
    p["camera_principal_point_xy"] = [GT["camera_principal_point_xy"][0] + 3.0, GT["camera_principal_point_xy"][1] - 3.0]
    p["clock_offset_stn_a_sec"] += 10.0
    p["clock_offset_stn_b_sec"] -= 10.0
    p["unanchored_entry_time_sec"][pos_tid] -= 15.0
    p["unanchored_inferred_altitude_ft"][pos_tid] += 2000.0
    ok, info = mod.evaluate(p, GT)
    assert ok, f"Within-tolerance prediction should pass: {info}"

    # Wrong STN-B clock offset must fail
    p = perfect_pred()
    p["clock_offset_stn_b_sec"] = p["clock_offset_stn_a_sec"]
    ok, _ = mod.evaluate(p, GT)
    assert not ok, "Collapsed single-station clock offset must fail"

    # Wrong projection model must fail
    p = perfect_pred()
    p["camera_projection_model"] = "equisolid"
    ok, _ = mod.evaluate(p, GT)
    assert not ok, "Wrong projection model must fail"

    # Uncalibrated principal point must fail
    p = perfect_pred()
    p["camera_principal_point_xy"] = [450.0, 450.0]
    ok, _ = mod.evaluate(p, GT)
    assert not ok, "Uncalibrated image-center principal point must fail"

    # Single false-positive Mode-A dry decoy must fail
    p = perfect_pred()
    p["unanchored_entry_time_sec"][dry_tid] = 1000.0
    p["unanchored_inferred_altitude_ft"][dry_tid] = 36000.0
    ok, _ = mod.evaluate(p, GT)
    assert not ok, "False positive on dry Mode-A decoy must fail"

    # Pooled early+late wind (60 m/s vs 73.9 m/s) must fail
    p = perfect_pred()
    p["late_jet_stream_wind_speed_mps"] = 60.0
    ok, _ = mod.evaluate(p, GT)
    assert not ok, "Unstratified pooled wind (60 m/s) must fail late-hour wind gate"

    # Duplicate or whitespace-colliding JSON keys must be rejected by strict loader
    for bad_json in ['{"a": 1, "a": 2}', '{"a": 1, " a ": 2}']:
        try:
            mod.load_json_strict(bad_json)
            raise AssertionError(f"Expected ValueError for {bad_json}")
        except ValueError:
            pass

    print("All 8 unit tests PASSED for v9 trans-contrail-adsb-attribution-001!")


if __name__ == "__main__":
    main()
