"""Reconcile observed events with independent commands and probe shortcuts."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from generate import (
    LOT_SEED,
    ROOT,
    controls,
    factory,
    machine_settings,
    make_lot,
    panel_record,
    relay_record,
)
from identifiability import prove
from trim import Response


def score(obj):
    with TemporaryDirectory() as folder:
        if obj is not None:
            data = obj if isinstance(obj, bytes) else json.dumps(obj).encode("utf-8")
            (Path(folder) / "answer.json").write_bytes(data)
        env = dict(
            os.environ,
            VLE_WORKSPACE_DIR=folder,
            VLE_LOG_DIR=folder,
            VLE_PYTHON=sys.executable,
        )
        subprocess.run(["bash", str(ROOT / "tests" / "test.sh")], check=True, env=env)
        return int((Path(folder) / "reward.txt").read_text())


def verify_field_links(photos):
    # Independent check of every ordered, axis-aligned placement supported by
    # the mechanical stage, including all four rotations of each photograph.
    g = np.array(
        [
            np.rot90(im, k)
            for p in photos
            for im in [cv2.imread(str(p))[:, :, 2]]
            for k in range(4)
        ]
    )
    y, x = np.mgrid[140:520:23, 490:650:13].reshape(2, -1)
    a = g[:, y, x].astype(np.float32)
    am = (a > 17).astype(np.float32)
    a *= am
    hits = []
    for d in range(400, 473):
        b = g[:, y, x - d].astype(np.float32)
        bm = (b > 17).astype(np.float32)
        b *= bm
        ss = (a * a) @ bm.T + am @ (b * b).T - 2 * (a @ b.T)
        for i, j in zip(*np.where(ss < 15**2 * x.size)):
            if i // 4 == j // 4:
                continue
            u = g[i, 80:-80:5, d::4]
            v = g[j, 80:-80:5, : 664 - d : 4]
            err = cv2.absdiff(u, v)[(u > 17) & (v > 17)].mean()
            hits.append((i // 4, j // 4, err))
    edges = {(i, j) for i, j, e in hits if e < 3.5}
    residuals = sorted(e for _, _, e in hits)
    assert len(edges) == sum(e < 3.5 for e in residuals)
    assert edges == {(j, i) for i, j in edges}
    left = set(range(162))
    while left:
        group = {min(left)}
        for _ in range(6):
            group |= {j for i, j in edges if i in group}
        assert len(group) == 6
        left -= group
    print(
        "directed field links",
        len(edges),
        "gap",
        list(map(float, residuals[len(edges) - 1 : len(edges) + 1])),
    )


def certify_trim(d):
    # Independent, unrolled integer impulse responses.
    x = np.array(
        [
            [[1 if c == "+" else -1 for c in line] for line in grid]
            for grid in d["trim"]
        ],
        dtype=np.int64,
    )
    offsets = [
        (t, y + a, w + b)
        for t, y, w in ((0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 5, 7))
        for a, b in (
            [(0, 0)] * 2 + [(p, q) for p in range(-1, 2) for q in range(-1, 2)]
        )
    ]
    K = np.zeros_like(x)
    for idx in offsets:
        K[idx] += 1
    out = sum(np.roll(x, idx, axis=(0, 1, 2)) for idx in offsets)
    shift = np.array(d["origins"])
    op = Response(K, shift)
    readings = op.shift(out, -1)
    sweep = d["sweep"]
    rows = np.argsort(d["row_bus"])
    cols = np.argsort(d["col_bus"])
    phase = np.array(d["piston_deg"])[sweep][:, rows][:, :, cols]
    # Differences are unambiguous despite coarse settings or half-turns.
    print("max fine span", np.ptp(readings, axis=0).max() * 0.52)
    assert np.ptp(readings, axis=0).max() * 0.52 < 30
    assert np.allclose(
        (phase - phase[0] + 30) % 60 - 30, 0.52 * (readings - readings[0]), atol=1.0e-10
    )
    centered = readings - readings.mean(0)
    # Verify each qualification condition over every competitor.
    for axis in (1, 2):
        v = np.moveaxis(centered, axis, 0).reshape(x.shape[axis], -1)
        v = v / np.linalg.norm(v, axis=1, keepdims=True)
        score = v @ v.T
        i = np.eye(len(v), dtype=bool)
        adjacent = np.roll(i, 1, 0) | np.roll(i, -1, 0)
        lo = score[adjacent].min()
        hi = score[~(i | adjacent)].max()
        print("spatial axis", axis, "minimum true similarity", lo, "largest false", hi)
        assert lo > hi
    aligned = op.shift(centered, 1)
    z = np.fft.fft2(aligned / np.linalg.norm(aligned, axis=(1, 2), keepdims=True))
    sims = np.fft.ifft2(z[:, None] * z[None].conj()).real
    k = np.arange(27)
    near = np.roll(k, -1)
    lo = sims[k, near, 0, 0].min()
    sims[k, near, 0, 0] = sims[near, k, 0, 0] = -np.inf
    sims[k, k] = -np.inf
    print(
        "temporal minimum true",
        lo,
        "largest false over distinct writes and translations",
        sims.max(),
    )
    assert lo > sims.max()

    # Find a separating normal for the box vertex x after projecting out
    # physical mirror baselines. The final check uses only integer sums.
    w = np.zeros_like(x, dtype=float)
    for step in range(80):
        signed = x * op.transpose(w)
        if signed.min() > 0.02:
            break
        clipped = x * np.maximum(1 - signed, 0)
        w += op.center(
            np.fft.ifftn(np.fft.fftn(clipped) * op.K / (abs(op.K) ** 2 + 4)).real
        )
    u = np.rint(100000 * op.shift(w, -1)).astype(np.int64)
    u = 27 * u - u.sum(axis=0)
    assert abs(u).max() < 10**10 and not np.any(u.sum(axis=0))
    v = np.stack([np.roll(a, s, axis=(0, 1)) for a, s in zip(u, shift, strict=True)])
    signed = x * sum(
        np.roll(v, tuple(-i for i in delta), axis=(0, 1, 2)) for delta in offsets
    )
    print(
        "integer separating margin",
        signed.min(),
        "nonpositive terms",
        np.sum(signed <= 0),
    )
    assert signed.min() > 0
    assert np.sum(out * v) == np.sum(signed)
    print("unique fine command signs", signed.size)


def probes(record):
    """Exercise the actual offline verifier on good, wrong and malformed records."""
    rows = record["primary"]
    target = {"primary": rows}
    raw = json.dumps(target).encode("utf-8")
    count = 0

    def check(obj, expected=0):
        nonlocal count
        assert score(obj) == expected, f"Verifier probe {count + 1}"
        count += 1

    check(target, 1)
    check(raw.ljust(65_536), 1)
    check(raw.ljust(65_537))
    check(None)
    for invalid in (
        b"",
        b"{",
        b"null",
        b"\xff",
        b"\xef\xbb\xbf" + raw,
        raw + raw,
        raw[:-1] + b"," + raw[1:],  # Duplicate valid key.
        raw[:-1] + b', "primary ": []}',
        b'{"primary": [NaN]}',
        b'{"primary": [Infinity]}',
        b'{"primary": [' + b"9" * 8192 + b"]}",
        {},
        rows,
        {"actuators": rows},
        {"primary": rows, "ring": []},
        {"primary": None},
        {"primary": "".join(rows)},
        {"primary": rows[:171]},
        {"primary": rows + [rows[0]]},
    ):
        check(invalid)
    for row in ("+" * 31, "-" * 33, "−" * 32, "+" * 31 + "\n", "0" * 32, 0, True, None):
        check({"primary": [row, *rows[1:]]})
    for course, entry in ((0, 0), (0, 31), (85, 15), (171, 0), (171, 31)):
        wrong = rows.copy()
        row = rows[course]
        opposite = "-" if row[entry] == "+" else "+"
        wrong[course] = row[:entry] + opposite + row[entry + 1 :]
        check({"primary": wrong})
    for wrong in (
        rows[::-1],
        [row[::-1] for row in rows],
        ["+" * 32] * 172,
        ["-" * 32] * 172,
    ):
        check({"primary": wrong})
    print(
        count,
        "verifier probes passed, including constant programs and single-sign errors",
    )


def main():
    photos = [
        ROOT / "environment" / "assets" / f"scan_{k:02d}.jpg" for k in range(1, 163)
    ]
    root = photos[0].parent
    names = (
        ["relay.png"]
        + [f"scan_{k:02d}.png" for k in range(1, 11)]
        + [f"pupil_{k}.png" for k in range(1, 9)]
    )
    assert set(photos) | {root / n for n in names} == set(root.iterdir())
    assert sum(p.stat().st_size for p in root.iterdir()) <= 30 * 2**20
    for n in names:
        with Image.open(root / n) as image:
            assert image.size == (1656, 1656) and not image.info
            assert image.mode == ("I;16" if n.startswith("scan") else "P")
            image.verify()
    for path in photos:
        with Image.open(path) as image:
            assert image.size == (664, 664) and not image.getexif()
            assert all(
                seg == "APP0" and data.startswith(b"JFIF")
                for seg, data in image.applist
            )
    verify_field_links(photos)
    _, d = make_lot(np.random.default_rng(np.random.SeedSequence(LOT_SEED).spawn(1)[0]))
    drive, schedule = controls()
    d.update(
        machine_settings()[-1],
        **schedule,
        **factory(),
        panel=panel_record(),
        relay=relay_record(),
    )
    from reader import generate as optical

    optical.record(d)
    target = {"primary": d["primary"]}
    assert target == json.loads((ROOT / "tests" / "gt.json").read_text())
    print(
        "independent settings and record agree, total directed pair contacts",
        np.sum(d["over"]),
    )
    prove(drive, schedule)
    certify_trim(d)
    probes(target)


if __name__ == "__main__":
    main()
