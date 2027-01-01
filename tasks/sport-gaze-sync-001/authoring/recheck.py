"""Check author evidence with the shipped verifier. Add --scan to repeat full search."""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

here = Path(__file__).resolve().parent
task = here.parent
tests = task / "tests"


def check(condition, description):
    if not condition:
        raise RuntimeError(description)


def read(rel):
    return json.loads((here / rel).read_text(encoding="utf-8"))


def run(rel):
    return json.loads(subprocess.check_output([sys.executable, str(here / rel)]))


def score(obj, expected):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        pred = d / "answer.json"
        report = d / "report.json"
        reward = d / "reward.txt"
        pred.write_text(json.dumps(obj), encoding="utf-8")
        subprocess.run(
            [
                sys.executable,
                str(tests / "evaluate.py"),
                "--gt",
                str(tests / "gt.json"),
                "--pred",
                str(pred),
                "--report",
                str(report),
                "--reward",
                str(reward),
            ],
            check=True,
        )
        check(reward.read_text().strip() == str(expected), "wrong reward")
        check(json.loads(report.read_text())["reward"] == expected, "wrong report")


def check_timing(gt):
    """Audit film-to-film registration and the arithmetic conditional on the onset."""
    t = read("timing.json")
    crop = t["eye_capture"]
    with (here / "registration.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    lo, hi = t["registration_first_edit_frame"], t["registration_last_edit_frame"]
    check(
        [int(r["edit_frame"]) for r in rows] == list(range(lo, hi + 1)),
        "registration coverage",
    )
    shifts = set()
    for row in rows:
        i, j = int(row["edit_frame"]), int(row["source_frame"])
        shifts.add(j - i)
        check(float(row["mae"]) < float(row["next_mae"]), "frame match")
        dt = j * 1001 / 30000 - i / t["viewing_edit_fps"]
        check(abs(float(row["offset_seconds"]) - dt) < 1e-7, "frame offset")
    check(len(shifts) == 1, "local frame shift")
    fps = t["viewing_edit_fps"]
    eye_start = Decimal(crop["first_pts"]) / crop["ticks_per_second"]
    edit_frame = (Decimal(str(t["eye_frame_0_edit_seconds"])) + eye_start) * fps
    end_frame = (
        Decimal(str(t["eye_frame_0_edit_seconds"]))
        + Decimal(crop["stop_pts_exclusive"]) / crop["ticks_per_second"]
    ) * fps
    check(lo <= edit_frame < end_frame <= hi, "crop inside registered interval")
    check(
        crop["stop_frame_exclusive"] - crop["first_frame"] == gt["duration"] * 30,
        "eye duration",
    )
    offset = shifts.pop()
    start = (edit_frame + offset) * 1001 / 30000
    mapped = t["derived"]
    check(
        t["reference_sha256"] == read("manifest.json")["environment/assets/reference.mp4"]
        and mapped["matched_frames"] == len(rows)
        and mapped["local_frame_offset"] == offset
        and mapped["reference_fps"] == "30000/1001",
        "matcher reference and registration",
    )
    check(
        (edit_frame / fps).quantize(Decimal("0.000001"))
        == Decimal(str(mapped["edit_crop_start_seconds"]))
        and mapped["reference_start_seconds"] == gt["start_seconds"]
        and Decimal(str(mapped["reference_end_exclusive_seconds"]))
        == Decimal(str(gt["start_seconds"])) + Decimal(str(gt["duration"])),
        "matcher interval",
    )
    check(
        start.quantize(Decimal("0.000001")) == Decimal(str(gt["start_seconds"])),
        "nominal onset",
    )
    check(
        start
        <= Decimal(str(gt["last_apex_seconds"]))
        < start + Decimal(str(gt["duration"])),
        "apex in excerpt",
    )
    print(
        f"Registration {len(rows)} frames. Nominal onset {start:.6f} s given the viewer anchor."
    )


for filename, digest in read("manifest.json").items():
    check(
        hashlib.sha256((task / filename).read_bytes()).hexdigest() == digest, filename
    )
gt = read("../tests/gt.json")
check_timing(gt)
measured = run("apex_audit.py")
check(measured["seconds"] == gt["last_apex_seconds"], "apex")
check(
    set(measured["threshold_sweep"].values()) == {measured["measured_frame"]},
    "apex stability",
)
results = read("baseline.json")
check(len(results["visual_trials"]) == 1, "visual trial count")
for trial in [*results["visual_trials"], results["text_only"]]:
    score(trial["prediction"], trial["reward"])
fresh = "--scan" in sys.argv
search = run("replay_evidence.py") if fresh else read("search_result.json")
check(search["eye_frames"] == gt["duration"] * 30, "eye frame count")
check(
    search["reference_frames"] * 1001 / 30000 == gt["reference_duration"],
    "match duration",
)
check(search["prediction"] == results["media_replay"]["prediction"], "media control")
check(len(search["search"]) == 12, "grid size")
check(all(len(row["matches"]) == 1 for row in search["search"]), "candidate count")
check(search["prediction"] is not None, "no consensus")
check(
    all(
        row["matches"][0]["apex_frame"] == measured["measured_frame"]
        for row in search["search"]
    ),
    "apex consensus",
)
score(search["prediction"], 1)
print("PASS", "full rescan" if fresh else "saved scan", search["prediction"])
