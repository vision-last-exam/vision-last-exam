"""Task-specific verifier regressions derived from local oracles and labels."""

import json
import re
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

# Only these tasks trim the relevant object keys under the tested contract.
KEY_FIELDS = {
    "forensics-ballistics-match-001": "assignments",
    "ind-machine-fault-av-001": "diagnoses",
    "phys-pour-volume-001": "pours_g",
    "trans-f1-speed-001": "speeds_kmh",
    "trans-fpv-heading-001": "heading_changes_deg",
    "trans-rail-speed-001": "speeds_kmh",
    "trans-rally-speed-001": "speeds_kmh",
    "trans-rally-speed-002": "speeds_kmh",
}
STEP = Decimal("1e-18")


def _raw(answer):
    return json.dumps(answer, ensure_ascii=False, allow_nan=False).encode()


def _substitute(raw, marker, replacement):
    if raw.count(marker) != 1:
        raise ValueError("Expected a unique numeric placeholder")
    return raw.replace(marker, replacement)


def _aliases(field, oracle):
    items = oracle[field]
    if not isinstance(items, dict) or not items or any(k != k.strip() for k in items):
        raise ValueError("Expected nonempty oracle mapping with unpadded keys")
    key = next(iter(items))
    value = items[key]
    wrong = next((v for v in items.values() if v != value), value) if isinstance(value, str) else 0
    if wrong == value:
        raise ValueError("Alias probe requires a distinct value")
    collision = {key + " ": wrong}
    padded = {(" " + k if k == key else k): v for k, v in items.items()}
    for name, mapping, reward in (
        ("alias-first", {**collision, **items}, 0),
        ("alias-last", {**items, **collision}, 0),
        ("alias-equal", {**items, key + " ": value}, 0),
        ("padded-key", padded, 1),
    ):
        yield name, _raw({**oracle, field: mapping}), reward


def _shots(shots):
    # Seven diagonals and one short offset average just under 0.08.
    if set(shots) != set("12345678"):
        raise ValueError("Expected shot IDs 1 through 8")
    inside = {k: (0.08, 0.04) for k in shots}
    inside["8"] = (0.0139, 0)
    for name, offsets, reward in (
        ("mean-inside", inside, 1),
        ("mean-exact", dict.fromkeys(shots, (0.08, 0)), 1),
        ("max-exact", {"1": (0.15, 0)}, 1),
        ("max-outside", {"1": (0.15, 0.0001)}, 0),
    ):
        moved = {}
        for key, (x, y) in shots.items():
            dx, dy = offsets.get(key, (0, 0))
            moved[key] = [round(x + dx, 4), round(y + dy, 4)]
        yield name, _raw({"shots": moved}), reward


def _slices(task):
    gt = json.loads((task / "tests/gt.json").read_text(encoding="utf-8"))
    rows = [r for r in gt["planes"] if r["basis"] in ("draft", "lecture")]
    required = [i for i, r in enumerate(rows) if r["basis"] == "lecture"]
    # Indices refer to scored slices only. 106/3 perfect slices out of 53
    # gives F1 = 4/5. Slice 49 spans 27 frames, so vary coverage by 1/27.
    if len(rows) != 53 or len(required) > 34 or gt.get("provisional_min_f1") != 0.8:
        raise ValueError("CTPA scoring assumptions changed")
    for i, frames in ((17, 3), (35, 3), (36, 9), (49, 27)):
        if i in required or rows[i]["last"] - rows[i]["first"] + 1 != frames:
            raise ValueError("CTPA partial slice changed")
    for name, full, partial, reward in (
        ("f1-exact-a", 35, {17: 1}, 1),
        ("f1-exact-b", 34, {17: 2, 35: 1, 36: 3}, 1),
        ("f1-below", 35, {49: 8}, 0),
        ("f1-above", 35, {49: 10}, 1),
    ):
        drafts = [i for i, r in enumerate(rows) if r["basis"] == "draft" and i not in partial]
        selected = required + drafts[:full - len(required)]
        runs = []
        for i in sorted(selected + list(partial)):
            row = rows[i]
            start = row["first"]
            end = start + partial[i] - 1 if i in partial else row["last"]
            runs.append([start, end, *row["points"][0]])
        yield name, _raw({"detections": runs}), reward


def _distances(oracle):
    # Substitute decimal tokens directly so a sub-float perturbation survives.
    answer = deepcopy(oracle)
    if "views" in answer:
        view = answer["views"]["view_02.png"]
        x, y = Decimal(str(view["center_x"])), Decimal(str(view["center_y"]))
        view.update(center_x="@x", center_y="@y")
        radius = 20
    else:
        x, y = (Decimal(str(v)) for v in answer["serves"]["serve_1"])
        answer["serves"]["serve_1"] = ["@x", "@y"]
        radius = 40
    a, b = radius * Decimal("0.96"), radius * Decimal("0.28")
    template = _raw(answer)
    for name, dx, dy, reward in (
        ("radius-exact", a, b, 1),
        ("radius-swapped", b, a, 1),
        ("radius-inside", a - STEP, b, 1),
        ("radius-outside", a + STEP, b, 0),
    ):
        raw = _substitute(template, b'"@x"', str(x + dx).encode())
        raw = _substitute(raw, b'"@y"', str(y + dy).encode())
        yield name, raw, reward


def _boxes(oracle):
    answer = deepcopy(oracle)
    frames = answer["cases"]
    x, y, u, v = map(Decimal, frames["case_1"]["f05"])
    # A containing box scaled by 1.6 and 1.25 has exactly twice the area.
    dx, dy = (u - x) * Decimal("0.3"), (v - y) / 8
    frames["case_1"]["f05"] = "@box"
    for name, left, reward in (("iou-exact", x - dx, 1), ("iou-below", x - dx - STEP, 0)):
        box = f"[{left},{y - dy},{u + dx},{v + dy}]".encode()
        yield name, _substitute(_raw(answer), b'"@box"', box), reward
    frames["case_1"]["f05"] = oracle["cases"]["case_1"]["f05"]
    a, b, c, d = frames["case_4"]["f45"]
    for name, box in (("negative-left", [-1, b, c, d]), ("past-right", [a, b, 768, d])):
        frames["case_4"]["f45"] = box
        yield name, _raw(answer), 0


def cases(task: Path, oracle: dict):
    """Yield (task-local case slug, raw answer bytes, expected binary reward)."""
    name = task.name
    if name in KEY_FIELDS:
        yield from _aliases(KEY_FIELDS[name], oracle)
    elif name == "geo-hydraulic-jump-001":
        raw = _raw(oracle)
        key = b'"froude_number":'
        estimates = oracle.get("estimates")
        if (not isinstance(estimates, dict) or not estimates or raw.count(key) != len(estimates)
                or any(not isinstance(v, dict) or "froude_number" not in v for v in estimates.values())):
            raise ValueError("Expected one Froude number per estimate")
        yield "duplicate-first", b'{"estimates":{},' + raw[1:], 0
        yield "duplicate-last", raw[:-1] + b',"estimates":{}}', 0
        yield "duplicate-nested", raw.replace(key, key + b"0," + key, 1), 0
    elif name in ("art-av-tapdance-sync-001", "ind-av-lathe-sync-001"):
        mapping = oracle["mapping"]
        if (not isinstance(mapping, dict) or len(mapping) < 2 or "video_99" in mapping
                or any(not isinstance(v, str) or v.endswith(".wav") for v in mapping.values())
                or len(set(mapping.values())) != len(mapping)):
            raise ValueError("Expected distinct bare audio IDs and an unused extra video ID")
        first, second = list(mapping)[:2]
        extra = {**mapping, "video_99": mapping[first]}
        yield "extra-video", _raw({"mapping": extra}), 0
        yield "duplicate-mapping", b'{"mapping":{},' + _raw(oracle)[1:], 0
        repeated = _raw({first: mapping[second]})[1:-1]
        yield "duplicate-video", b'{"mapping":{' + repeated + b',' + _raw(mapping)[1:] + b'}', 0
        yield "wav-suffix", _raw({"mapping": {k: v + ".wav" for k, v in mapping.items()}}), 1
    elif name in ("comm-lipread-address-en-001", "comm-lipread-address-fr-001"):
        transcript = oracle.get("transcript")
        if not isinstance(transcript, str) or not re.match(r"\S+ \S", transcript):
            raise ValueError("Expected a word separator in transcript")
        for label, sep, reward in (("u2010", "\u2010", 1), ("u2011", "\u2011", 1), ("joined", "", 0)):
            text = transcript.replace(" ", sep, 1)
            yield label, _raw({"transcript": text}), reward
    elif name == "sport-cueball-leave-001":
        yield from _shots(oracle["shots"])
    elif name == "med-ctpa-localize-001":
        yield from _slices(task)
    elif name in ("geo-petrography-xpl-001", "sport-tennis-serve-001"):
        yield from _distances(oracle)
    elif name == "med-ultrasound-lesion-001":
        yield from _boxes(oracle)
