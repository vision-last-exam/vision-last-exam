"""Recheck the shipped reel, the ledger, video-only solver and offline grader."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
import scipy

from baselines import controls
from reference_solver import LABELS, R2, classify, infer, views


ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / "environment/assets/inspection_reel.mp4"


def check_screen(included):
    with Path(__file__).with_name("candidate_screen.csv").open() as f:
        pool = list(csv.DictReader(f))
    with Path(__file__).with_name("screening_scores.csv").open() as f:
        scores = list(csv.DictReader(f))
    assert len(pool) == len({r["measurement_id"] for r in pool}) == 210
    assert len({r["x3p_sha256"] for r in pool}) == 210
    assert len({r["bullet_id"] for r in pool}) == 35
    attempts = {r["measurement_id"]: [] for r in pool if r["bullet"] != "1"}
    for row in scores:
        history = attempts[row["measurement_id"]]
        assert len(history) == int(row["field"]) < 6
        assert not history or history[-1]["qualified"] == "0"
        passed = (float(row["minimum_open_margin"]) >= .028
                  and float(row["minimum_closed_margin"]) >= .025)
        assert int(passed) == int(row["qualified"])
        history.append(row)
    recorded = {r["measurement_id"]: r for r in included}
    qualified = []
    for r in pool:
        mid = r["measurement_id"]
        if r["bullet"] == "1":
            role = "withheld_control" if r["barrel"] in {"02", "07"} else "gallery"
            assert r["field"] == "0"
        else:
            history = attempts[mid]
            if history[-1]["qualified"] == "1":
                role = "question"
                assert r["field"] == history[-1]["field"]
                qualified.append(history[-1])
            else:
                role = "unused"
                assert len(history) == 6 and r["field"] == ""
        assert role == r["role"]
        assert (mid in recorded) == (role in {"gallery", "question"})
        if mid in recorded:
            assert all(recorded[mid][k] == value for k, value in r.items() if k != "role")
    assert len(qualified) == 64
    return {"physical_measurements": len(pool), "roles": Counter(r["role"] for r in pool),
            "question_candidates": len(attempts), "field_attempts_to_first_success_or_limit": len(scores),
            "accepted_by_field": dict(sorted(Counter(r["field"] for r in qualified).items())),
            "minimum_open_margin_required": .028, "minimum_closed_margin_required": .025,
            "minimum_open_margin_retained": min(float(r["minimum_open_margin"]) for r in qualified),
            "minimum_closed_margin_retained": min(float(r["minimum_closed_margin"]) for r in qualified)}


def check_source():
    with Path(__file__).with_name("measurements.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len({r["measurement_id"] for r in rows}) == 112
    assert len({r["x3p_sha256"] for r in rows}) == 112
    known, truth = {}, {}
    for i, row in enumerate(rows):
        assert int(row["start_frame"]) == 18*i
        if i < 48:
            assert known.setdefault(row["barrel"], LABELS[i // 6]) == row["view"][0]
        else:
            assert row["view"] == f"Q{i-47:02}"
            truth[row["view"]] = known.get(row["barrel"], "OUT")
    for i in range(0, 48, 6):
        assert len({r["bullet_id"] for r in rows[i:i+6]}) == 1
        assert {int(r["land"]) for r in rows[i:i+6]} == set(range(1, 7))
    assert len(known) == 8 and len({r["barrel"] for r in rows[48:]}) == 10
    refs = {r["bullet_id"] for r in rows[:48]}
    questions = {r["bullet_id"] for r in rows[48:]}
    assert not refs & questions
    assert json.loads((ROOT / "tests/gt.json").read_text()) == {"assignments": truth}
    return truth, {"unique_source_measurements": len(rows), "reference_bullets": len(refs),
                   "questioned_bullets": len(questions), "shared_bullets": 0,
                   "labels": Counter(truth.values()), "selection": check_screen(rows)}


def media():
    cmd = ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(VIDEO)]
    probe = json.loads(subprocess.check_output(cmd))
    assert len(probe["streams"]) == 1
    track = probe["streams"][0]
    assert track["codec_type"] == "video" and track["codec_name"] == "h264"
    assert (track["width"], track["height"]) == (320, 320)
    assert track["pix_fmt"] == "yuv420p" and track["avg_frame_rate"] == "18/1"
    assert int(track["nb_frames"]) == 2016 and float(track["duration"]) == 112
    tags = track.get("tags", {})
    assert set(tags) <= {"language", "handler_name", "vendor_id"}
    assert set(probe["format"]["tags"]) <= {"major_brand", "minor_version", "compatible_brands"}
    assert VIDEO.stat().st_size <= 26*1024**2
    assert list(VIDEO.parent.iterdir()) == [VIDEO]
    region = R2 < 135**2
    hashes, frames = set(), set()
    stats = []
    for i, stack in enumerate(views(VIDEO)):
        hashes.add(sha256(stack.tobytes()).hexdigest())
        frames.update(sha256(im.tobytes()).hexdigest() for im in stack)
        interior = stack[:, region]
        # Limited-range video conversion can map a clipped highlight to 250–255.
        glints = (interior >= 250).sum(axis=0)
        visible = ((interior > 3) & (interior < 252)).sum(axis=0)
        texture = np.std(np.diff(stack[:, 70:250, 70:250].astype(np.float32), axis=2), axis=(1, 2))
        stats.append({"view_index": i,
                      "mean_near_clipped_flashes": float(glints.mean()),
                      "fraction_two_to_four": float(np.mean((glints >= 2) & (glints <= 4))),
                      "usable_at_least_half": float(np.mean(visible >= 9)),
                      "temporal_sd_median": float(np.median(interior.std(axis=0))),
                      "median_spatial_difference_sd": float(np.median(texture))})
    assert len(hashes) == 112 and len(frames) == 2016
    minima = {k: min(s[k] for s in stats) for k in stats[0] if k != "view_index"}
    assert minima["usable_at_least_half"] > .90 and minima["temporal_sd_median"] > 1
    return {"bytes": VIDEO.stat().st_size, "sha256": sha256(VIDEO.read_bytes()).hexdigest(),
            "distinct_views": len(hashes), "distinct_frames": len(frames), "audio_streams": 0,
            "container_tags": probe["format"]["tags"], "track_tags": tags,
            "region": "Radius 135 pixels. Near-clipped means level 250 or above. Usable means level 4 to 251 for at least 9 frames. Spatial check uses adjacent columns of the center 180 by 180 square.",
            "mean_near_clipped_flashes": float(np.mean([s["mean_near_clipped_flashes"] for s in stats])),
            "fraction_two_to_four": float(np.mean([s["fraction_two_to_four"] for s in stats])),
            "minima": minima, "by_view": stats}


def grade(work, name, answer):
    folder = work / name
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / "answer.json"
    file.write_text(json.dumps(answer))
    env = dict(os.environ, VLE_LOG_DIR=str(folder), VLE_PRED_FILE=str(file), VLE_PYTHON=sys.executable)
    subprocess.run(["bash", str(ROOT / "tests/test.sh")], env=env, check=True, capture_output=True)
    record = json.loads((folder / "report.json").read_text())
    assert record["reward"] == int((folder / "reward.txt").read_text()) and "correct" in record
    print(name, record, flush=True)
    return record


def summarize(ev, truth):
    scores = ev["queries"]
    positives = [k for k, v in truth.items() if v != "OUT"]
    negatives = [k for k, v in truth.items() if v == "OUT"]
    def best(k):
        return max(scores[k]["scores_A_to_H"])
    low, high = min(map(best, positives)), max(map(best, negatives))
    return {"minimum_label_margin": min(row["margin"] for row in scores.values()),
            "minimum_accepted": low, "maximum_excluded": high, "separation": low - high,
            "cutoff": ev["cutoff"]}


def main(work):
    truth, split = check_source()
    results = {"task_version": "0.2.0", "source": split, "media": media(),
               "versions": {"numpy": np.__version__, "scipy": scipy.__version__, "opencv": cv2.__version__},
               "scope": "Selected comparison set. The screen used known source labels and three temporal subsets. These checks demonstrate consistency on this reel, not out-of-sample accuracy.",
               "margin_definition": "Highest score minus second-highest among eight barrel scores and an OUT score four robust standard deviations above the median cross-barrel gallery score.",
               "solver": {}, "baselines": {}}
    for name, parity in (("all", None), ("even", 0), ("odd", 1)):
        answer, ev = infer(VIDEO, parity)
        report = grade(work, name, answer)
        assert answer["assignments"] == truth and report["reward"] == 1
        metrics = summarize(ev, truth)
        assert metrics["minimum_label_margin"] >= .025
        results["solver"][name] = {**report, **metrics}
        if parity is None:
            results["evidence"] = ev["queries"]
    for name, matrix in controls(VIDEO):
        answer, ev = classify(matrix)
        report = grade(work, name, answer)
        assert report["reward"] == 0
        scores = np.array([row["scores_A_to_H"] for row in ev["queries"].values()])
        report["cutoff"] = ev["cutoff"]
        labels = np.array([LABELS.index(truth[f"Q{j+1:02}"]) for j in range(64)])
        guess = scores.argmax(axis=1)
        report["known_top1_before_rejection"] = int(np.sum(guess == labels))
        report["out_predictions"] = list(answer["assignments"].values()).count("OUT")
        # A deliberately favorable retrospective upper bound on a single threshold.
        values = scores.max(axis=1)
        report["best_correct_over_all_thresholds"] = max(
            int(np.sum(np.where(values <= threshold, 8, guess) == labels))
            for threshold in [-np.inf, *values])
        assert report["best_correct_over_all_thresholds"] < 64
        results["baselines"][name] = report
    assert len(results["baselines"]) == 8
    (work / "uniqueness_audit.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path, help="Scratch directory outside the task")
    main(parser.parse_args().work.resolve())
