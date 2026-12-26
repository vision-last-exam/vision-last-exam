#!/usr/bin/env python3
"""Rebuild from the deposit or audit a packaged task offline."""
import argparse
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import cv2
import imageio_ffmpeg
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

sys.dont_write_bytecode = True
import recording as source
import reference_solver as ref

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment" / "assets"
REFERENCE = ROOT / "authoring" / "reference_solver.py"
AUDIT = ROOT / "authoring" / "uniqueness_audit.json"
GT = ROOT / "tests" / "gt.json"
SCRIPT = ROOT / "solution" / "solve.sh"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def oracle():
    code = REFERENCE.read_text().split("# Standalone entry point")[0]
    return ('''#!/usr/bin/env bash
set -euo pipefail
"${VLE_PYTHON:-python3}" -I - <<'PYTHON'
''' + code + '''workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
solve(workspace, workspace / "answer.json")
PYTHON
''')


def inspect_media():
    paths = sorted(ASSETS.iterdir())
    assert {p.name for p in paths} == {k+".mp4" for k in source.NAMES} | {"queries.json"}
    assert json.loads((ASSETS/"queries.json").read_text()) == source.questions()
    size = sum(p.stat().st_size for p in paths)
    assert size <= 22*1024**2
    files = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)} for p in paths}
    for name, shot in zip(source.NAMES, source.SHOTS):
        path = ASSETS/(name+".mp4")
        probe = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-count_frames", "-show_format", "-show_streams",
            "-show_chapters", "-of", "json", path]))
        stream, = probe["streams"]
        assert stream["codec_type"] == "video" and not probe["chapters"]
        assert stream["width"] == stream["height"] == ref.SIDE
        assert stream["avg_frame_rate"] == "10/1" and stream["start_pts"] == 0
        assert int(stream["nb_read_frames"]) == (shot[2]-shot[1])//3+1
        assert probe["format"]["tags"] == {"major_brand": "isom", "minor_version": "512",
                                           "compatible_brands": "isomiso2avc1mp41"}
        tags = stream["tags"]
        assert tags["language"] == "und" and tags["handler_name"] == "VideoHandler"
        assert set(tags) <= {"language", "handler_name", "vendor_id"}
        assert tags.get("vendor_id", "[0][0][0][0]") == "[0][0][0][0]"
        assert not stream.get("side_data_list") and b"x264" not in path.read_bytes()
        files[path.name]["frames"] = int(stream["nb_read_frames"])
    return {"files": files, "bytes": size, "video_streams": 14, "other_streams": 0,
            "chapters": 0, "non_default_metadata_tags": 0,
            "frames": sum(v.get("frames", 0) for v in files.values())}


def agreement(a, b):
    assert a.shape == b.shape == (288, 35, 2)
    for x, y in zip(a, b):
        d = cdist(x, y)
        assert (d.argmin(0) == np.arange(35)).all() and (d.argmin(1) == np.arange(35)).all()
    diff = np.linalg.norm(a-b, axis=-1)
    assert diff.max() < 3
    return {"mutual_nearest": int(diff.size), "fraction": 1.0,
            "median_distance_px": float(np.median(diff)), "max_distance_px": float(diff.max())}


def describe_detector(result, truth, native):
    prediction, (query, data, edges, ranking, paths, margins, steps) = result
    assert prediction == truth and ranking[0][1] == source.ORDER
    joins = []
    first = np.cumsum([len(data[k]) for k in source.ORDER])[:-1]
    for k, (a, b) in enumerate(zip(source.ORDER, source.ORDER[1:])):
        join = edges[a, b]
        assert (join.orientation, join.shift) == source.relative(k)
        assert min(join.pose_margin, join.gap_margin) > 0
        joins.append(dict(pair=[a, b], **asdict(join)))
    words = ref.histories(query, paths)
    assert words == ref.histories(query, paths, 8) == ref.histories(query, paths, 18)
    assert len(set(map(tuple, prediction["terminal_positions"].values()))) == 35
    assert margins.min() > 5
    # A bonus larger than the score of an entire path forces inclusion
    # of one specific later clip (at most one incoming edge per clip).
    forced = {}
    for name in source.NAMES[12:]:
        boosted = {k: ref.Join(**{**asdict(v), "score": v.score + 20*(k[1] == name)})
                   for k, v in edges.items()}
        score, path = ref.orderings(query["anchor"], boosted)[0]
        assert name in path and score-20 < ranking[0][0]
        forced[name] = {"best_score": score-20, "margin": ranking[0][0]-(score-20)}
    metrics = {
        "forced_distractor": forced,
        "best_path_score": ranking[0][0], "runner_up_score": ranking[1][0],
        "order_margin": ranking[0][0]-ranking[1][0], "runner_up_order": ranking[1][1],
        "joins": joins, "exact_gaps": 11, "exact_camera_transforms": 11,
        "min_margin_over_other_gaps": min(j["gap_margin"] for j in joins),
        "min_margin_over_out_of_tolerance_gaps": min(j["tolerance_margin"] for j in joins),
        "min_pose_margin_at_chosen_gap": min(j["pose_margin"] for j in joins),
        "min_blackout_alternative_gap_px": float(margins[first].min()),
        "min_visible_alternative_gap_px": float(np.delete(margins, first, axis=0).min()),
        "max_bridge_residual_px": float(steps[first].max()),
        "min_terminal_rounding_margin_px": float((4-abs((paths[-1]+4)%8-4)).min()),
        "angular_runs_identical_at_8_13_18_degrees": True,
        "exact_submission_before_grading": True,
    }
    if native is not None:
        metrics["native_comparison"] = agreement(paths, native)
    return metrics


def appearance(data):
    first = [next(ref.frames(ASSETS/(n+".mp4"))) for n in source.NAMES]
    patches = [cv2.getRectSubPix(first[0], (19, 19), tuple(p)) for p in source.SEEDS]
    template = np.mean(patches, axis=0).round().astype("uint8")
    exact = cardinal = 0
    for i, frame in enumerate(first):
        def quality(k):
            score = cv2.matchTemplate(frame, ref.warp(template, k), cv2.TM_CCOEFF_NORMED)
            return np.partition(score.ravel(), -250)[-250:].mean()
        k = max(range(8), key=quality)
        estimated = source.camera(0)[1] @ ref.D4[k]
        actual = source.camera(i)[1]
        exact += int(np.array_equal(estimated, actual))
        cardinal += int(np.array_equal(estimated[0], actual[0]))
    tests = {}
    for name, values in [
        ("median_detection_count", [np.median(list(map(len, data[n]))) for n in source.NAMES]),
        ("green_mean", [f.mean() for f in first]),
        ("green_std", [f.std() for f in first]),
        ("clip_length", [len(data[n]) for n in source.NAMES]),
    ]:
        tests[name] = {"in_epoch_range": [float(min(values[:12])), float(max(values[:12]))],
                       "later_values": [float(v) for v in values[12:]]}
    return {"first_frame_template_correct_bright_axis_of_14": cardinal,
            "first_frame_template_correct_D4_of_14": exact, "measurements": tests}


def flow_paths(data, edges):
    """Pyramidal LK with camera compensation and snapping to detected grains."""
    tracks = []
    for k, name in enumerate(source.ORDER):
        for i, frame in enumerate(ref.frames(ASSETS/(name+".mp4"))):
            candidates = data[name][i]
            if not tracks:
                pred = source.SEEDS
            else:
                target = frame
                if not i:
                    join = edges[source.ORDER[k-1], name]
                    affine = np.c_[np.eye(2), join.shift]
                    target = cv2.warpAffine(ref.warp(frame, join.orientation), affine, frame.shape)
                    candidates = ((candidates-ref.CENTER) @ ref.D4[join.orientation] +
                                  ref.CENTER + join.shift)
                old = tracks[-1].astype(np.float32)
                pred, valid, _ = cv2.calcOpticalFlowPyrLK(previous, target, old, None)
                pred = np.where(valid, pred, old)
            indices = linear_sum_assignment(cdist(pred, candidates))[1]
            tracks.append(data[name][i][indices])
            previous = frame
    return np.array(tracks)


def ablate(result):
    truth, (query, data, edges, _, paths, _, _) = result
    order, gaps = truth["ordered_clips"], truth["gap_frames"]
    independent = []
    offset = 0
    for a, b in zip(order, order[1:]):
        offset += len(data[a])
        join = edges[a, b]
        candidates = data[b][0]
        mapped = (candidates-ref.CENTER) @ ref.D4[join.orientation] + ref.CENTER + join.shift
        cost = cdist(paths[offset-1], mapped)
        idx = linear_sum_assignment(cost)[1]
        assigned = cdist(paths[offset], candidates).argmin(1)
        u, v = ref.bridge(data[a], data[b], join)
        prev = cdist(paths[offset-1], data[a][-1]).argmin(1)
        kinetic = linear_sum_assignment(cdist(u[prev], v))[1]
        independent.append({"pair": [a, b], "nn_wrong": int((cost.argmin(1) != assigned).sum()),
                            "hungarian_wrong": int((idx != assigned).sum()),
                            "kinematic_wrong": int((kinetic != assigned).sum())})
    cases, summary = {}, {"per_gap_reset_to_true_ids": independent}
    for name, model in [
        ("static_hungarian", ref.track(query, data, order, edges, static=True)[0]),
        ("static_nearest", ref.track(query, data, order, edges, static=True, greedy=True)[0]),
        ("compensated_lucas_kanade", flow_paths(data, edges)),
    ]:
        wrong = np.linalg.norm(model-paths, axis=2) > 5
        summary[name] = {"wrong_terminal_ids": int(wrong[-1].sum()),
                         "wrong_visible_tag_frames": int(wrong.sum())}
        cases[name] = ref.answer(query, model, order, gaps)
    assert min(v["hungarian_wrong"] for v in independent) > 0
    assert not any(v["kinematic_wrong"] for v in independent)
    summary["tagged_joins"] = len(independent)*len(query["seeds"])
    summary["reset_errors"] = {key: sum(row[key] for row in independent)
                               for key in ("nn_wrong", "hungarian_wrong", "kinematic_wrong")}
    return summary, cases


def grade(tmp, truth, cases):
    work, logs = tmp / "workspace", tmp / "logs"
    shutil.copytree(ASSETS, work)
    env = dict(os.environ, VLE_WORKSPACE_DIR=str(work), VLE_LOG_DIR=str(logs),
               VLE_PYTHON=sys.executable)
    answer = work / "answer.json"
    results = {}

    def verify(name, expected=0):
        subprocess.run(["bash", ROOT/"tests"/"test.sh"], env=env,
                       check=True, stdout=subprocess.PIPE)
        report = json.loads((logs/"report.json").read_text())
        assert report["reward"] == expected, (name, report)
        assert (logs/"reward.txt").read_bytes() == f"{expected}\n".encode(), name
        results[name] = report

    verify("nop")
    for name, payload in cases.items():
        answer.write_text(json.dumps(payload))
        verify(name, int(name in {"template", "gaussian"}))
    for name, payload in {
        "encoding": b"\xff", "syntax": b'{"ordered_clips":', "non_finite": b'{"a":NaN}',
        "too_long": b" "*65537, "too_deep": b"["*2000 + b"]"*2000,
        "duplicate": b'{"gap_frames":[],'+json.dumps(truth).encode()[1:],
    }.items():
        answer.write_bytes(payload)
        verify(name)
    for name in ("extra", "boolean", "float", "position", "gap_off_two", "gap_off_one",
                 "gap_outside", "swap", "wrong_changes", "distractor", "missing_pair"):
        p = deepcopy(truth)
        point, order = p["terminal_positions"]["P01"], p["ordered_clips"]
        if name == "extra":
            p["extra"] = None
        elif name == "boolean":
            p["neighbor_changes"]["E01"][0] = False
        elif name == "float":
            point[0] = float(point[0])
        elif name == "position":
            point[0] += 8
        elif name == "gap_off_two":
            p["gap_frames"][0] -= 2
        elif name == "gap_off_one":
            p["gap_frames"][0] -= 1
        elif name == "gap_outside":
            p["gap_frames"][0] = 17
        elif name == "swap":
            order[1], order[2] = order[2], order[1]
        elif name == "wrong_changes":
            p["neighbor_changes"]["E01"][0] += 1
        elif name == "distractor":
            order[-1] = source.NAMES[-1]
        else:
            del p["neighbor_changes"]["E01"]
        answer.write_text(json.dumps(p))
        verify(name, int(name == "gap_off_one"))
    answer.unlink()
    subprocess.run(["bash", SCRIPT], env=env, check=True, cwd=work)
    assert json.loads(answer.read_text()) == truth
    verify("oracle", 1)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--source", type=Path, help="deposited MP4 or verified sparse copy")
    group.add_argument("--audit-only", action="store_true", help="offline public-input tests")
    parser.add_argument("--refresh", action="store_true", help="regenerate labels, oracle and audit")
    args = parser.parse_args()
    if args.audit_only and args.refresh:
        parser.error("refresh requires the native source")
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        native = None
        report = {}
        if args.audit_only:
            truth = json.loads(GT.read_text())
        else:
            src, exported = tmp/"source.mp4", tmp/"export"
            source.source_file(src, args.source)
            exported.mkdir()
            source.export(src, exported)
            truth, native, report["native_witness"] = source.native_tracks(src)
            assert min(b["travel_0.6_to_1.3_diameters_after_rigid"]
                       for b in report["native_witness"]["blackouts"]) >= 6
            ASSETS.mkdir(exist_ok=True, parents=True)
            for path in sorted(exported.iterdir()):
                dest = ASSETS/path.name
                shutil.copyfile(path, dest)
                os.utime(dest, (946684800, 946684800))
        report["media"] = inspect_media()
        if args.audit_only:
            assert report["media"] == json.loads(AUDIT.read_text())["media"]
        report["search"] = {"anchored_orders": math.perm(13, 11), "directed_pairs": 14*13,
                            "D4": 8, "shifts_per_orientation": (2*ref.BOUND+1)**2,
                            "gap_candidates": list(ref.GAPS)}
        a = ref.reconstruct(ASSETS)
        b = ref.reconstruct(ASSETS, "gaussian")
        report["template_hungarian"] = describe_detector(a, truth, native)
        report["gaussian_nearest"] = describe_detector(b, truth, native)
        report["appearance"] = appearance(a[1][1])
        for measure in report["appearance"]["measurements"].values():
            lo, hi = measure["in_epoch_range"]
            assert all(lo <= v <= hi for v in measure["later_values"])
        report["agreement"] = agreement(a[1][4], b[1][4])
        assert ref.histories(a[1][0], a[1][4]) == ref.histories(b[1][0], b[1][4])
        report["agreement"].update({"visible_true_frames": len(a[1][4]), "terminal_positions": 35,
                                    "neighbor_pairs": 36, "changes": sum(
                                        sum(v) for v in truth["neighbor_changes"].values())})
        report["ablations"], cases = ablate(a)
        cases.update(template=a[0], gaussian=b[0])
        if args.refresh:
            SCRIPT.write_text(oracle())
            SCRIPT.chmod(0o755)
            GT.write_text(json.dumps(truth, indent=2)+"\n")
        assert SCRIPT.read_text() == oracle() and json.loads(GT.read_text()) == truth
        report["local_test_sh"] = grade(tmp, truth, cases)
        report["versions"] = {"python": sys.version.split()[0], "opencv": cv2.__version__,
                              "numpy": np.__version__, "scipy": scipy.__version__,
                              "imageio_ffmpeg": imageio_ffmpeg.__version__}
        output = json.dumps(report, indent=2)+"\n"
        if args.refresh:
            AUDIT.write_text(output)
        print(output, end="")


if __name__ == "__main__":
    main()
