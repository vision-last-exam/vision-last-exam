"""Check archived frame matches, fork selection and group membership offline."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
VALIDATION = HERE.parent / "validation"
SEASONS = ("summer", "winter", "fall", "spring")


def rows(name):
    with (HERE / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def check(source):
    records = json.loads((VALIDATION / "records.json").read_bytes())
    points = json.loads((VALIDATION / "rail_points.json").read_bytes())
    switches = json.loads((HERE / "switches.json").read_bytes())
    matches = rows("frame_matches.csv")
    pool = rows("candidates.csv")
    assert len(matches) == len(records) == 49 and len(pool) == 140
    assert {m["F"] for m in matches} == set(records) == set(switches) == set(points)
    by_rgb = defaultdict(list)
    expected = {(SEASONS[v["season"] - 1], v["frame"] - 1 + d)
                for v in records.values() for d in (-1, 0, 1)}
    assert {(c["season"], int(c["key_index_zero"])) for c in pool} == expected
    for c in pool:
        by_rgb[c["RGB_SHA256"]].append(c)
        assert int(c["frame"]) == 125 * int(c["key_index_zero"])
        assert float(c["sec"]) == int(c["frame"]) / 25

    groups = defaultdict(set)
    controls = []
    for m in matches:
        name = m["F"]
        v = records[name]
        assert (m["source"], m["N"], m["flip"]) == (v["source"], v["near"], str(v["flip"]))
        assert m["season"] == SEASONS[v["season"] - 1]
        assert int(m["L4R_index"]) == v["frame"] == int(m["key_index_zero"]) + 1
        digest = m["RGB_SHA256"]
        if source:
            with Image.open(source / v["source"]) as im:
                assert im.size == (1920, 1080) and im.mode == "RGB"
                digest = hashlib.sha256(im.tobytes()).hexdigest()
            annotation = json.loads((source / v["annotations"]).read_bytes())
            assert annotation["switches"] == switches[name]
            for track, data in points[name]["tracks"].items():
                assert data == annotation["tracks"][track]
        hits = by_rgb[digest]
        assert len(hits) == 1 and all(m[k] == val for k, val in hits[0].items()), name
        assert float(m["mae_match"]) == 0
        controls.extend(float(m[k]) for k in ("mae_minus5s", "mae_plus5s"))
        groups[int(hits[0]["frame"])].add(name)
    assert len(controls) == 98 and min(controls) > 0
    print("Unique RGB matches in the 140-frame pool:", len(matches),
          "(source PNGs)" if source else "(recorded hashes)")
    print("Recorded adjacent-frame controls:", len(controls), "MAE", min(controls), max(controls))

    # Compare with the grading key only after grouping by presentation frame.
    key = json.loads((HERE.parents[1] / "tests/gt.json").read_bytes())
    sites = {frozenset(g["surveys"]): g for g in key}
    assert len(sites) == len(groups) == 17 and set(sites) == set(map(frozenset, groups.values()))
    empty = multi = 0
    for m in matches:
        name = m["F"]
        v = records[name]
        site = sites[frozenset(groups[int(m["frame"])])]
        survey = site["surveys"][name]
        assert v["near"] == survey["near"] and v["flip"] == survey["flip"]
        # Consistency check using the reconstructed X and the original switch boxes.
        x = v["crop_xyxy"][0] + survey["crossing"][0]
        _, top, _, bottom = v["near_crop"]
        forks = {i: s for i, s in switches[name].items() if s["kind"] == "fork"}
        candidates = []
        for i, s in forks.items():
            a, b = s["marks"]
            if (top <= max(a["y"], b["y"]) < bottom
                    and min(a["x"], b["x"]) <= x <= max(a["x"], b["x"])):
                candidates.append(i)
        assert candidates == [v["switch"]] == [m["switch_id"]], name
        chosen = forks[v["switch"]]
        assert chosen == points[name]["switch"]
        assert chosen["direction"] == m["L4R_direction"] == site["open_side"] == m["gt_open_side"]
        if chosen["track_ids"]:
            assert set(map(str, chosen["track_ids"])) == {v["ego"], v["alternate"]}
        else:
            empty += 1
            multi += len(forks) > 1
    print("Matching groups:", len(groups), "unique fork checks and direction agreements:", len(matches))
    print("Missing track IDs:", empty, "including multiple facing forks:", multi)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to keep assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Parent of the four extracted L4R_NLB folders")
    check(parser.parse_args().source)
