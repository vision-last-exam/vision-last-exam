"""Rebuild the evidence record. Source-side checks are separate from public extraction."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import ablation_baselines
import build_assets as build
import evidence
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
sys.path.insert(0, str(ROOT / "tests"))
import evaluate


def probe(path, times=False):
    flags = (
        ["-select_streams", "v", "-show_entries", "frame=best_effort_timestamp_time"]
        if times
        else ["-show_streams", "-show_format", "-show_chapters"]
    )
    return json.loads(
        subprocess.check_output(["ffprobe", "-v", "error", "-of", "json", *flags, str(path)])
    )


def release():
    files = sorted(ASSETS.iterdir())
    assert [p.name for p in files] == ["room_mono.wav", "wall.avi"]
    size = sum(p.stat().st_size for p in files)
    assert size <= 25 * 2**20
    entries = {}
    for p in files:
        info = probe(p)
        assert not info.get("chapters") and len(info["streams"]) == 1
        stream, fmt = info["streams"][0], info["format"]
        assert float(fmt["duration"]) == 8 and not fmt.get("tags") and not stream.get("tags")
        if p.suffix == ".avi":
            assert (
                stream["codec_name"],
                stream["width"],
                stream["height"],
                stream["r_frame_rate"],
                stream["nb_frames"],
            ) == ("h264", 1024, 384, "30/1", "240")
        else:
            assert (stream["codec_name"], stream["channels"], stream["sample_rate"]) == (
                "pcm_s16le",
                1,
                "22050",
            )
            raw = p.read_bytes()
            assert len(raw) == 44 + 2 * 22050 * 8 and raw[36:40] == b"data"
        entries[p.name] = {
            "bytes": p.stat().st_size,
            "sha256": sha256(p.read_bytes()).hexdigest(),
            "streams": 1,
            "duration_sec": 8,
            "codec": stream["codec_name"],
            "stream_tags": {},
            "format_tags": {},
            "chapters": 0,
        }
    return {"asset_bytes": size, "asset_MiB": round(size / 2**20, 6), "files": entries}


def source_checks(source, temp, video, rigs, audio, gt):
    timestamps, media = {}, {}
    for i, f in build.extract(source, temp):
        timestamps[i] = np.array(
            [float(j["best_effort_timestamp_time"]) for j in probe(f, True)["frames"]]
        )
        media[i] = build.decode(f)
    assert build.targets(media) == gt
    camera = np.empty_like(video)
    strokes = defaultdict(list)
    mixed = np.zeros((4, 44100))
    mirrored = 0
    frames = defaultdict(set)
    seeds, trims, microphones, sources, filters = set(), [], set(), set(), set()
    seen = set()
    for p, panel in enumerate(build.EDL["panels"]):
        for w, cut in enumerate(panel["takes"]):
            slot, e = cut["slot"], cut["event"]
            d = panel["d"] if slot else 0
            i, start, rate, _col, flip, gain, seed, *_ = e
            echo_lag = e[9] if len(e) > 9 else 0
            echo_gain = e[10] if len(e) > 10 else 0
            assert i not in seen
            seen.add(i)
            member = build.EDL["sources"][str(i)][0]
            assert rigs[p, w] == ("suspeso_" in member)
            mirrored += flip
            ix = build.picture_indices(e, d).astype(int)
            for idx in (ix, ix + 1):
                frames[i].update(idx)
                assert np.max(abs(timestamps[i][idx] - idx / 30)) < 1e-6
            v_meta, y, t = media[i]
            p25 = build.picture_25_indices(v_meta, e, d)
            assert p25.min() >= 0 and p25.max() < len(v_meta[0]) - 1
            sources.add(sha256(v_meta[0].tobytes()).hexdigest())
            microphones.add(sha256(y.tobytes()).hexdigest())
            direct = (1000 * t - start) / rate
            camera[p, w] = direct - d
            interval = {
                "source_id": i,
                "panel": p + 1,
                "take": w + 1,
                "slot": slot,
                "first_camera_frame": int(ix.min()),
                "last_camera_frame": int(ix.max() + 1),
            }
            if slot:
                seeds.add(seed)
                h = build.room(seed, echo_lag, echo_gain)
                assert 0.65 <= h[0] <= 1.05
                filters.add(sha256(h.tobytes()).hexdigest())
                strokes[slot - 1].append((direct, video[p, w] + d, i))
                mixed[slot - 1] += build.sound(y, e)
                interval.update(
                    first_mic_sample=int(np.floor(1470 * start * 0.001)),
                    last_mic_sample=int(np.floor((1470 * start + 44099 * 2 * rate) * 0.001)) + 1,
                )
            else:
                assert gain == 0
            trims.append(interval)
    assert len(microphones) == len(sources) == len(seen) == 48
    assert len(filters) == len(seeds) == 36
    raw = np.rint(mixed * 30000 / abs(mixed).max()).astype("<i2").tobytes()
    assert raw == (ASSETS / "room_mono.wav").read_bytes()[44:]
    direct = np.empty((4, 9))
    shifted = np.empty((4, 9))
    for key, row in strokes.items():
        assert len(row) == len({r[2] for r in row}) == 9
        direct[key], shifted[key], _ = zip(*sorted(row))
    matched_audio = np.array(
        [[audio[j, int(np.argmin(np.abs(audio[j] - direct[j, k])))] for k in range(9)] for j in range(4)]
    )
    gap = np.diff(direct, axis=1)
    live_mask = np.array([[cut["slot"] > 0 for cut in panel["takes"]] for panel in build.EDL["panels"]])
    errors = {}
    for label, resid in [
        ("video_vs_source_live", (video - camera)[live_mask]),
        ("video_vs_source_all", video - camera),
        ("mono_vs_source", matched_audio - direct),
        ("shifted_video_vs_mono", shifted - matched_audio),
    ]:
        delta = abs(resid)
        errors[label] = {
            "n": delta.size,
            "median": float(np.median(delta)),
            "p95": float(np.quantile(delta, 0.95)),
            "maximum": float(delta.max()),
        }
    assert abs((video - camera)[live_mask]).max() < 0.5 and abs(matched_audio - direct).max() < 0.5
    assert gap.min() > 2
    # Certify the complete assignment a second time, starting from isolated attacks.
    alt, check = evidence.certificate(camera, direct, 0.20)
    assert alt == [gt]
    delta = 0.03
    assert abs(shifted - matched_audio).max() + 2 * delta < evidence.CANONICAL_TOL
    assert np.min(np.diff(audio, axis=1)) > 2 * delta
    return {
        "original_trials": len(media),
        "distinct_decoded_camera_streams": len(sources),
        "distinct_decoded_mic_streams": len(microphones),
        "maximum_uses_per_trial": 1,
        "repeated_source_intervals": 0,
        "visual_appearances": 48,
        "muted": 12,
        "suspended_cymbal_takes": int(rigs.sum()),
        "horizontal_reflections": mirrored,
        "routed_strokes": 36,
        "distinct_room_filters": len(filters),
        "slots": len(strokes),
        "distinct_trials_per_slot": 9,
        "distinct_source_frames": sum(map(len, frames.values())),
        "closest_adjacent_attack_ms": float(gap.min() * 1000 / 30),
        "median_adjacent_attack_ms": float(np.median(gap) * 1000 / 30),
        "waveform_reconstructed_byte_for_byte": True,
        "isolated_reference": "Linearly interpolated 10%-of-peak crossing of 147-sample window RMS at 44100 Hz",
        "absolute_error_frames": errors,
        "isolated_timing_certificate": check,
        "independently_bounded_perturbation_frames": delta,
        "source_intervals_inclusive_zero_based": trims,
    }


def affine_control(x):
    # In-memory positive control. Admix a warped copy of the same waveform in
    # all four slots. No part of this control is written to the public files.
    clock = np.arange(x.shape[1])
    copies = np.stack(
        [
            np.interp((clock - shift) * rate, clock, x[0], left=0, right=0)
            for shift, rate in [(-150, 0.985), (0, 1.0), (535, 1.005), (940, 1.012)]
        ]
    )
    check = ablation_baselines.affine_scan(0.5 * (x + copies))
    assert min(check[name]["supported_seeds"] for name in ("coarse", "fine")) > 0
    return check


def grade(folder, payload=None, oracle=False, expected=0):
    folder.mkdir()
    env = dict(
        os.environ,
        VLE_WORKSPACE_DIR=str(folder),
        VLE_LOG_DIR=str(folder / "logs"),
        VLE_PYTHON=sys.executable,
    )
    if oracle:
        subprocess.run(["bash", ROOT / "solution/solve.sh"], env=env, check=True)
        assert (folder / "answer.json").read_bytes() == (ROOT / "tests/gt.json").read_bytes()
    elif payload is not None:
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        (folder / "answer.json").write_bytes(raw)
    subprocess.run(["bash", ROOT / "tests/test.sh"], env=env, check=True, timeout=10)
    result = json.loads((folder / "logs/report.json").read_text())
    assert int((folder / "logs/reward.txt").read_text()) == result["reward"] == expected
    return result


def negative_tests(temp, gt):
    raw = json.dumps(gt).encode()
    invalid = [
        b"",
        b"null",
        b"[]",
        b"{}",
        b"\xff",
        b"\xef\xbb\xbf" + raw,
        b" " * 65536 + raw,
        b'{"panels":[],' + raw[1:],
        b'{"extra":0,' + raw[1:],
        b"[" * 1500 + b"]" * 1500,
        raw.decode().encode("utf-16"),
    ]
    for item in (b"1.0", b"true", b"1e0", b"NaN", b"Infinity", b"null", b'"1"'):
        assert b"[1," in raw
        invalid.append(raw.replace(b"[1,", b"[" + item + b",", 1))
    for j, bad in enumerate(invalid):
        grade(temp / f"invalid-{j}", bad)
    # Check every alternative menu entry for every field independently.
    changes = 0
    entries = [[0]] + [[s, k] for s in range(1, 5) for k in range(1, 10)]
    for p, row in enumerate(gt["panels"]):
        for w, answer in enumerate(row):
            pred = deepcopy(gt)
            for candidate in entries if w else evidence.DELAYS:
                if candidate == answer:
                    continue
                pred["panels"][p][w] = candidate
                assert evaluate.evaluate(pred, gt)["reward"] == 0
                changes += 1
    return {"invalid_files_rejected": len(invalid), "single_entry_changes_rejected": changes}


def harbor_checks(folder):
    results = {}
    for agent, expected in [("oracle", 1), ("nop", 0)]:
        job = folder / f"register-{agent}-v2"
        data = json.loads((job / "result.json").read_text())
        assert data["n_total_trials"] == data["stats"]["n_completed_trials"] == 1
        assert data["stats"]["n_errored_trials"] == 0
        (report,) = job.glob("*/verifier/report.json")
        assert int(report.with_name("reward.txt").read_text()) == expected
        results[agent] = json.loads(report.read_text())
        assert results[agent]["reward"] == expected
    return results


def audit(args, tmp):
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    report = {"task": ROOT.name, "version": "0.3.0", "media": release()}
    video, rigs = evidence.picture(ASSETS)
    sound, separation = evidence.audio(ASSETS)
    report["minimum_twelfth_to_thirteenth_peak_ratio"] = float(separation.min())
    report["minimum_ninth_to_tenth_peak_ratio"] = float(separation.min())
    report["public_evidence"] = []
    for tol in (0.47, 0.49, 0.53):
        solutions, cert = evidence.certificate(video, sound, tol)
        assert solutions == [gt]
        report["public_evidence"].append(cert)
    report["consistent_tolerance_stability"] = evidence.stability_certificate(
        video,
        sound,
        tol=evidence.CANONICAL_TOL,
        delta=evidence.PERTURBATION_BOUND,
        assets_folder=ASSETS,
        nominal_rigs=rigs,
    )
    _, report["wider_tolerance_diagnostic"] = evidence.certificate(video, sound, 0.69, max_choices=64)
    report["source_audit"] = source_checks(args.source, tmp, video, rigs, sound, gt)
    scan = json.loads(args.scan.read_text())
    assert scan["panel_frames"] == 2880 and scan["frames"] == 240
    report["face_review"] = {
        "panel_frames": scan["panel_frames"],
        "source_frames": scan["source_frames"],
        "source_takes": scan["source_takes"],
        "detections": len(scan["flags"]),
        "review": "Manual result for the released sheets is in PROVENANCE.md",
    }
    # Tie the manual inspection to the exact scan output and the released wall.
    # Different detector versions or different media require a fresh review.
    if (
        sha256(args.scan.read_bytes()).hexdigest()
        == "e83879f196de3460b71695c6e4525f5a2f37bcc37e02efc65fc51bf2e0a8cc04"
        and report["media"]["files"]["wall.avi"]["sha256"]
        == "35002db6c8503db0b26d6d28f8489f804b9b2457ee269e8081f23715590dfc03"
    ):
        report["face_review"]["confirmed_visible_faces"] = 0
    report["grader"] = {
        "oracle": grade(tmp / "oracle", oracle=True, expected=1),
        "nop": grade(tmp / "nop"),
        "measured_edit": grade(tmp / "measured", solutions[0], expected=1),
        "negative": negative_tests(tmp, gt),
    }
    report["baselines"] = {}
    for name, pred in ablation_baselines.predictions(ASSETS, video, sound):
        rows = pred["panels"]
        assert sorted(row[0] for row in rows) == list(evidence.DELAYS)
        entries = []
        for row in rows:
            assert len(row) == 5 and row[1:].count([0]) == 1
            live = [v for v in row[1:] if v[0]]
            js = [v[0] for v in live]
            assert len(set(js)) == 3
            entries.extend(live)
        assert sorted(entries) == [[j, k] for j in range(1, 5) for k in range(1, 10)]
        result = grade(tmp / name, pred)
        assert result["complete_panels"] / 12 < 0.35
        result["complete_panel_fraction"] = result["complete_panels"] / 12
        report["baselines"][name] = result
    x = evidence.waveform(ASSETS)
    scan = ablation_baselines.affine_scan(x)
    assert scan["recovered_clusters"] == 0
    scan["response"] = "abstain"
    scan["grader"] = grade(tmp / "affine_no_clusters")
    scan["reward"] = scan["grader"]["reward"]
    report["baselines"]["affine_scan"] = scan
    report["affine_positive_control"] = affine_control(x)
    if args.harbor:
        report["harbor_docker"] = harbor_checks(args.harbor)
    if args.rebuild:
        for rel in ["tests/gt.json", "environment/assets/wall.avi", "environment/assets/room_mono.wav"]:
            assert (ROOT / rel).read_bytes() == (args.rebuild / rel).read_bytes()
        report["clean_rebuild_byte_identical"] = True
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("scan", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--harbor", type=Path)
    parser.add_argument("--rebuild", type=Path)
    cli = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        record = audit(cli, Path(directory))
    cli.out.write_text(json.dumps(record, indent=2) + "\n")
