"""Independent forward check and controls via Pillow and integer summed-area tables."""

import csv
import math
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def rows(path):
    with path.open() as f:
        return list(csv.reader(f))[1:]


def make_table(path):
    im = np.array(Image.open(path))[:, :, 1]
    height, width = im.shape
    ii = np.zeros((height + 1, width + 1), np.int64)
    ii[1:, 1:] = im.cumsum(axis=0, dtype=np.int64).cumsum(axis=1)
    means = []
    for radius in (0, 1, 2, 4, 7, 13, 22):
        low, high = -radius, radius + 1

        def field(i, j):
            return ii[22 + i : height - 22 + i : 2, 22 + j : width - 22 + j : 2]

        total = (
            field(high, high) - field(high, low) - field(low, high) + field(low, low)
        )
        n = (2 * radius + 1) ** 2
        means.append(((total + n // 2) // n).astype(np.int16))
    return -np.diff(np.stack(means), axis=0)


def sample(table, center):
    x, y = center
    return table[:, (y - 22) // 2, (x - 22) // 2]


def check_geometry(grid, path, footprint, foreign):
    with Image.open(path) as pic:
        width, height = pic.size
    locations = np.vstack([grid.reshape(-1, 2), foreign])
    assert grid.shape == (6, 6, 2)
    assert len(np.unique(locations, axis=0)) == 37
    assert (locations % 2 == 0).all()
    assert (locations >= 22).all() and (locations < [width - 22, height - 22]).all()
    dc = np.diff(grid, axis=1)
    dr = np.diff(grid, axis=0)
    assert (dc == dc[0]).all() and (dr == dr[:, :1]).all()
    axes = []
    for step in (dc[0], dr[:, 0]):
        axis = int(np.argmax(np.abs(step[0])))
        axes.append(axis)
        forward = step[:, axis] * np.sign(step[0, axis])
        assert (forward >= 48).all() and (forward <= 64).all()
        assert (np.abs(step[:, 1 - axis]) <= 8).all()
    assert set(axes) == {0, 1}
    mask = np.zeros((6, 6), bool)
    for site in footprint:
        mask[site] = True
    assert (mask.sum(axis=0) == 3).all() and (mask.sum(axis=1) == 3).all()
    for omitted in footprint:
        subset = mask.copy()
        subset[omitted] = False
        adjacency = np.eye(12, dtype=np.int32)
        adjacency[6:, :6] = subset.T
        adjacency[:6, 6:] = subset
        assert (np.linalg.matrix_power(adjacency, 11) > 0).all()


def calibration_checks(assets, log, holes):
    # Check the same constraints with local, one-step, scalar tests on Q.
    # The head can be recovered directly from a 2x2 mixed difference.
    raw = log["calibration"]
    assert len(raw) == 22 and all(v in range(-4, 5, 2) for v in raw)
    table = np.array(raw).reshape(11, 2)
    feasible, affected, details = {}, {}, {}
    records = sorted(set(log) - {"calibration"})
    for key in records:
        ref = log[key]
        frame = np.array(ref["frame"])
        assert np.array_equal(frame.T @ frame, np.eye(2))
        p = np.array(ref["nominal_scan"])
        q = np.array(ref["sensor_scan"])
        assert q.shape == (6, 6, 2)
        assert len(np.unique(q.reshape(-1, 2), axis=0)) == 36
        assert (q % 2 == 0).all()
        width, height = Image.open(assets / (ref["plate"] + ".jpg")).size
        # Any admissible calibration can shift by at most 10 * 4 + 4.
        assert (q >= 22 + 44).all()
        assert (q < [width - 22 - 44, height - 22 - 44]).all()
        assert np.array_equal(q[0, 0], p[0, 0])
        second = (q[1, 0] + q[0, 1] - q[0, 0] - q[1, 1]) @ frame
        assert np.array_equal(second, 2 * table[-1])
        edge_domains = []
        for r in range(6):
            for c in range(6):
                offset = (q[r, c] - p[r, c]) @ frame
                calc = table[:c].sum(0) + table[5:5+r].sum(0)
                if (r + c) % 2:
                    calc += table[-1]
                assert np.array_equal(calc, offset)
        for is_row in (0, 1):
            axis = q.swapaxes(0, 1) if is_row else q
            for i in range(5):
                for component in (0, 1):
                    domain = set(range(-4, 5, 2))
                    for j in range(6):
                        measured = (axis[j, i + 1] - axis[j, i]) @ frame
                        sign = 1 if (i + j) % 2 == 0 else -1
                        val = measured[component] - sign * table[-1, component]
                        center = 56 if component == is_row else 0
                        domain = {v for v in domain if abs(val - v - center) <= 8}
                    assert raw[len(edge_domains)] in domain
                    edge_domains.append(domain)
        feasible[key] = edge_domains
        targets = [ref["replaced_index"], *[holes[key][i] for i in (1, 2, 3)]]
        counts = []
        for r, c in targets:
            varying = list(range(c)) + list(range(5, 5 + r))
            ranges = []
            for k in range(2):
                possible = {0}
                for step in varying:
                    offsets = edge_domains[2 * step + k]
                    possible = {x + v for x in possible for v in offsets}
                ranges.append(len(possible))
            counts.append(math.prod(ranges))
        details[key] = dict(
            independent_step_calibrations=math.prod(map(len, edge_domains)),
            feasible_intended_pixel_counts=counts,
            uncorrected_coordinates_exact=sum(
                np.array_equal(q[r, c], p[r, c]) for r, c in targets
            ),
        )
        affected[key] = targets
    def overlap(group):
        return [set.intersection(*values) for values in zip(*(feasible[k] for k in group))]

    assert overlap(records) == [{i} for i in raw[:20]]
    for dropped in records:
        kept = [k for k in records if k != dropped]
        domains = overlap(kept)
        remaining = math.prod(map(len, domains))
        assert remaining > 1
        # Check real ambiguity of the surviving requested coordinates.
        answers = set()
        for vector in itertools.product(*domains):
            pairs = np.array(vector).reshape(10, 2)
            signature = []
            for k in kept:
                for r, c in affected[k]:
                    signature.extend(pairs[:c].sum(0) + pairs[5:5+r].sum(0))
            answers.add(tuple(signature))
        assert len(answers) > 1
        details[dropped]["calibrations_after_deletion"] = remaining
        details[dropped]["distinct_surviving_coordinate_answers"] = len(answers)
    return details


def check(assets, log, diagnostics):
    measures = {}
    limits = np.array([2, 2, 2, 1, 1, 1])
    positions = {}
    holes = {}
    totals = {}
    counts = []
    report = {}
    for r, i, *v in rows(assets / "readings.csv"):
        measures.setdefault(r, {})[int(i)] = np.array(v, np.int16)
    for r, y, x in rows(assets / "footprint.csv"):
        positions.setdefault(r, []).append((int(y), int(x)))
    for r, i, y, x in rows(assets / "targets.csv"):
        holes.setdefault(r, {})[int(i)] = (int(y), int(x))
    for path in sorted(assets.glob("*.jpg")):
        plate = path.stem
        sig = make_table(path)
        flat = sig.reshape(6, -1)
        for record, entries in measures.items():
            ref = log[record]
            current = ref["plate"] == plate
            grid = np.array(ref["nominal_scan"])
            sensor = np.array(ref["sensor_scan"])
            ordered = list(map(tuple, ref["rows_in_ID_order"]))
            misplaced = tuple(ref["replaced_index"])
            clean = [p for p in ordered if p != misplaced]
            assert len(clean) == 17
            assert sorted(ordered) == sorted(positions[record])
            if current:
                valid = unique = best = strictly_best = order = 0
                corrected = np.array([grid[rc] for rc in clean])
                matrix = np.array([[*rc, 1] for rc in clean])
                affine, *_ = np.linalg.lstsq(matrix, corrected, rcond=None)
                targets = [misplaced, *(holes[record][i] for i in (1, 2, 3))]
                assert not set(targets[1:]).intersection(ordered)
                assert len(set(targets)) == 4
                check_geometry(grid, path, ordered, ref["foreign_center"])
                projected = np.array([[*rc, 1] for rc in targets]) @ affine
                snapped = np.rint(projected / 2) * 2
                distances = (
                    (snapped - np.array([grid[rc] for rc in targets])) ** 2
                ).sum(axis=1)
            for i, entry in entries.items():
                indices = np.flatnonzero(np.abs(flat[0] - entry[0]) <= limits[0])
                for j in range(1, 6):
                    test = np.abs(flat[j, indices] - entry[j]) <= limits[j]
                    indices = indices[test]
                assert (
                    len(indices)
                    == diagnostics[record + plate]["candidate_counts"][i - 1]
                )
                if not current:
                    continue
                site = ordered[i - 1]
                at_site = sample(sig, sensor[site])
                fits = np.all(np.abs(at_site - entry) <= limits)
                assert fits == (site != misplaced)
                if site == misplaced:
                    foreign = sample(sig, ref["foreign_center"])
                    assert (np.abs(foreign - entry) <= limits).all()
                    donor_gap = int(np.max(np.abs(at_site - entry) - limits))
                    continue
                valid += int(fits)
                counts.append(len(indices))
                unique += int(len(indices) == 1)
                cost = ((flat[:, indices] - entry[:, None]) ** 2).sum(axis=0)
                at_cost = int(((at_site - entry) ** 2).sum())
                best += int(at_cost == cost.min())
                strictly_best += int(
                    at_cost == cost.min() and np.count_nonzero(cost == at_cost) == 1
                )
                order += int(site == positions[record][i - 1])
            if current:
                report[record] = {
                    "all_17_true_consistent": valid == 17,
                    "donor_margin_in_channel_units": donor_gap,
                    "footprint_order_exact_sites": order,
                    "locally_unique": unique,
                    "lowest_residual_including_ties": best,
                    "lowest_residual_strictly": strictly_best,
                    "oracle_affine_exact_holes": int((distances == 0).sum()),
                    "oracle_affine_squared_errors": distances.astype(int).tolist(),
                }
    for key in (
        "footprint_order_exact_sites",
        "locally_unique",
        "lowest_residual_including_ties",
        "lowest_residual_strictly",
        "oracle_affine_exact_holes",
    ):
        totals[key] = sum(r[key] for r in report.values())
    totals["genuine_readings"] = len(counts)
    totals["median_candidate_count_correct_plate"] = float(np.median(counts))
    totals["max_candidate_count_correct_plate"] = max(counts)
    totals["min_donor_margin"] = min(
        r["donor_margin_in_channel_units"] for r in report.values()
    )
    controls = calibration_checks(assets, log, holes)
    return dict(records=dict(sorted(report.items())), aggregate=totals, calibration=controls)


if __name__ == "__main__":
    log = json.loads(Path(sys.argv[2]).read_text())
    diagnostics = json.loads(Path(sys.argv[3]).read_text())
    print(json.dumps(check(Path(sys.argv[1]), log, diagnostics), indent=2))
