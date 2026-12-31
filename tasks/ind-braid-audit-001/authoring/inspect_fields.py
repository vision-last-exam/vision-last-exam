"""Cross-check the optical and textile measurements with the independent record."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "solution/reader")]

from assemble import assemble
from bundles import unbundle
from inspect_plate import _measure
from read_braid import guides, reconstruct
from relay import restore
from wiring import correct, recover


def check():
    images = ROOT / "environment/assets"
    counts = []
    residuals = []
    for photo in sorted(images.glob("pupil_*.png")):
        direction, ports, residual = _measure(photo)
        print(photo.name, direction, len(ports), residual)
        counts.append(len(ports))
        residuals.append(residual)
    assert sum(counts) == 8396 and max(residuals) < 0.04
    print("Worst pupil residual in pitches", max(residuals))
    views = assemble([images / f"scan_{j:02d}.jpg" for j in range(1, 163)])
    views, _ = unbundle(views)
    diagnostics = []
    restored = [restore(correct(v), guides, diagnostics) for v in views]
    record, (front, rear), _ = reconstruct(
        restored, diagnostics, list(map(recover, views))
    )

    # Bring in the manufacturing record only after recovering all sections.
    import generate as gen

    specimen, truth = gen.make_lot(
        np.random.default_rng(np.random.SeedSequence(gen.LOT_SEED).spawn(1)[0])
    )
    assert record["exit"] == truth["exit"] and record["over"] == truth["over"]
    count = np.zeros(4, int)
    for lot, a, b in zip(specimen, front, rear, strict=True):
        pos = 0
        for (width, top), (other, bottom) in zip(a, b, strict=True):
            assert width == other == int(lot[pos, 0]) + 1
            layers = lot[pos : pos + width, 1]
            assert top == layers.argmax() and bottom == layers.argmin()
            if width == 3:
                (middle,) = set(range(3)) - {top, bottom}
                assert layers[middle] == 0
            count[width] += 1
            pos += width
        assert pos == 32
    print("Correctly resolved groups of width one, two, three", *count[1:])
    _, control = gen.controls()
    for key in ("ring", "indexing", "actuators"):
        assert record[key] == control[key]
    assert record["trim"] == gen.factory()["trim"]
    print("Ring, course shifts, 5504 effective signs and 41472 trim signs match")
    from reader import generate as optical

    optical.record(control)

    def matches(rows):
        return sum(
            a == b
            for a, b in zip("".join(rows), "".join(control["primary"]), strict=True)
        )

    print(
        "All plus, all minus, effective signs as primary",
        matches(["+" * 32] * 172),
        matches(["-" * 32] * 172),
        matches(record["actuators"]),
    )


if __name__ == "__main__":
    check()
