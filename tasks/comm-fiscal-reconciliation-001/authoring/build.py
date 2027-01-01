"""Extract the complete original recto and verso. Verify the reference readings
against the curated diplomatic transcript and a monetary balance identity.
python build.py directory_with_original_zips fresh_output_directory
"""

from pathlib import Path
import io
import json
import sys
import xml.etree.ElementTree as ET
import zipfile

from PIL import Image

base = "BayHStA_AS_Lit_Oe_463_202"
# Each row identifies the full set of place-value groups in the relevant clause.
readings = {
    "receipts": ("r", 39, 40, "iii Cᵒ Mᵒ t̅ xi Mᵒ v Cᵒ iiii t̅ v ß xviii đ"),
    "expenditure": ("v", 17, 18, "ii Cᵒ Mᵒ lxxviii Mᵒ t̅ ii Cᵒ xxvii t̅ lxxii đ"),
    "counterclaim": ("v", 33, 34, "xlv Mᵒ iiii C ii t̅ v ß xxviii đ"),
    "due": ("v", 38, 38, "xii Mᵒ cᵒ xxv t̅ lxxxii đ"),
    "interim": ("v", 21, 21, "xxxiii Mᵒ ii cᵒ lxxvii"),
    "first_cash": ("r", 27, 27, "v Mᵒ cccᵒ xii t̅ iii ß viii đ"),
    "first_h": ("r", 28, 28, "Mᵒ vnd xlv"),
    "second_cash": ("r", 34, 35, "Cᵒ Mᵒ xlviii Mᵒ t̅ vi Cᵒ xxxiii t̅ v ß vnd xxviii đ"),
    "second_h": ("r", 36, 37, "xxxviiii Mᵒ viii Cᵒ xxv"),
    "second_r": ("r", 37, 37, "iiii"),
    "total_h": ("r", 41, 41, "xviiii Mᵒ vii Cᵒ vnd lxxxii"),
    "total_r": ("v", 1, 1, "Cᵒ lxiiii"),
    "out_h": ("v", 23, 23, "Cᵒ Mᵒ xliii Mᵒ viii Cᵒ vnd lxxiiii"),
    "out_r": ("v", 28, 28, "ii Cᵒ vnd l"),
    "balance_h": ("v", 26, 26, "lxxiii Mᵒ vnd ii vnd lxxxx"),
    "balance_r": ("v", 30, 30, "lxxxvi"),
    "rate_h": ("v", 26, 26, "vi ß vnd xxv đ"),
    "rate_r": ("v", 31, 31, "v ß đ"),
}


def numeral(line, unit):
    scale = 1 if unit == "coin" else 240
    total = 0
    v = 0
    for w in line.split():
        if w == "vnd":
            continue
        if w in ("t̅", "ß", "đ"):
            total += v * {"t̅": 240, "ß": 30, "đ": 1}[w]
            v = 0
        elif w in ("Cᵒ", "cᵒ", "C", "Mᵒ"):
            if v >= 1000 and not w.startswith("M"):
                total += v * scale
                v = 0
            v = max(v, 1) * (1000 if w.startswith("M") else 100)
        else:
            total += v * scale
            digits = [
                {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}[c] for c in w.rstrip("ᵒ")
            ]
            v = sum(-a if a < b else a for a, b in zip(digits, digits[1:] + [0]))
    return total + v * scale


def audit(a):
    H = a["balance_h"]
    R = a["balance_r"]
    return {
        "income": [
            a["receipts"] - a["first_cash"] - a["second_cash"],
            a["total_h"] - a["first_h"] - a["second_h"],
            a["total_r"] - a["second_r"],
        ],
        "debt": [
            a["interim"] - a["receipts"] + a["expenditure"],
            H - a["out_h"] + a["total_h"],
            R - a["out_r"] + a["total_r"],
        ],
        "conversion": a["counterclaim"] - (H * a["rate_h"] + R * a["rate_r"]),
        "closing": a["due"] - a["counterclaim"] + a["interim"],
    }


def trans(root, side):
    with zipfile.ZipFile(root / "transcriptions.zip") as z:
        page = ET.fromstring(z.read("transcriptions/" + base + side + ".xml"))
    return page.findall(".//{*}TextLine")


def extract(root, out):
    folder = out / "assets"
    folder.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(root / "images.zip") as z:
        for side, name in (("r", "recto"), ("v", "verso")):
            image = Image.open(io.BytesIO(z.read("images/" + base + side + ".jpg")))
            assert image.size == (2235, 3439)
            plain = Image.new("RGB", image.size)
            plain.paste(image)
            plain.save(
                folder / (name + ".jpg"), quality=94, subsampling=0, optimize=True
            )
    rowmap = {}
    prices = {}
    for label, (side, i, j, tokens) in readings.items():
        rows = trans(root, side)[i - 1 : j]
        text = " ".join(
            " ".join(row.findtext("{*}TextEquiv/{*}Unicode").split()) for row in rows
        )
        assert tokens in text, (text, tokens)
        pts = [
            tuple(map(int, s.split(",")))
            for row in rows
            for s in row.find("{*}Coords").get("points").split()
        ]
        x, y = zip(*pts)
        rowmap[label] = [side, i, j, [min(x), min(y), max(x) + 1, max(y) + 1], tokens]
        prices[label] = numeral(
            tokens,
            "coin"
            if label.endswith(("_h", "_r")) and not label.startswith("rate")
            else "money",
        )
    balance = prices["receipts"] - prices["expenditure"]
    assert prices["interim"] == balance // 240 * 240
    assert prices["counterclaim"] - balance == prices["due"]
    print("Independent closing check", prices, "omitted minor units", balance % 240)
    (out / "gt.json").write_text(json.dumps(audit(prices)) + "\n")
    (out / "source_rows.json").write_text(
        json.dumps(rowmap, indent=1, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]))
