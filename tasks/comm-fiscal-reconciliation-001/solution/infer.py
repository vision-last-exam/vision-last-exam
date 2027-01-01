"""A visual transcription followed by reconciliation. No source XML at runtime."""

from pathlib import Path
import sys, json
from PIL import Image, ImageOps


def cash(pounds, shillings, pennies):
    return 240 * pounds + 30 * shillings + pennies


def review(root):
    for name, extents in [
        ("recto", [(1945, 2170), (2470, 2865), (2890, 3230)]),
        (
            "verso",
            [
                (240, 380),
                (1180, 1600),
                (1595, 1950),
                (1950, 2300),
                (2300, 2540),
                (2675, 2820),
            ],
        ),
    ]:
        with Image.open(root / (name + ".jpg")) as im:
            assert im.size == (2235, 3439)
            if "--show" in sys.argv:
                for top, end in extents:
                    strip = im.crop((0, top, im.width, end)).convert("L")
                    ImageOps.autocontrast(strip, cutoff=1).save(f"{name}-{top}.png")
    # The two detailed receipts on the recto.
    first = [cash(5 * 1000 + 300 + 12, 3, 8), 1000 + 45, 0]
    second = [
        cash((100 + 48) * 1000 + 6 * 100 + 33, 5, 28),
        39 * 1000 + 8 * 100 + 25,
        4,
    ]
    # The last gold posting runs across the physical page turn.
    received = [
        cash(3 * 100 * 1000 + 11 * 1000 + 5 * 100 + 4, 5, 18),
        19 * 1000 + 7 * 100 + 82,
        100 + 64,
    ]
    spent = [
        cash((200 + 78) * 1000 + 2 * 100 + 27, 0, 72),
        143 * 1000 + 8 * 100 + 74,
        200 + 50,
    ]
    written = [cash(33 * 1000 + 2 * 100 + 77, 0, 0), 73 * 1000 + 2 + 90, 86]
    unit_prices = [cash(0, 6, 25), cash(0, 5, 0)]
    credit = cash(45 * 1000 + 4 * 100 + 2, 5, 28)
    final = cash(12 * 1000 + 100 + 25, 0, 82)
    balance = [(a - b) * s for a, b, s in zip(received, spent, [1, -1, -1])]
    assert final == credit - balance[0]
    return dict(
        income=[a - b - c for a, b, c in zip(received, first, second)],
        debt=[a - b for a, b in zip(written, balance)],
        conversion=credit - sum(n * x for n, x in zip(written[1:], unit_prices)),
        closing=final - (credit - written[0]),
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    out = json.dumps(review(root))
    print(out)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(out + "\n")
