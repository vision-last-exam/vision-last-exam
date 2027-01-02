#!/usr/bin/env python3
"""Build tasks/comm-palimpsest-undertext-001 from Archimedes Palimpsest OPenn band rows.

usage: python3 -I make_palim_task.py OUT_DIR RAW_DIR TEI_XML

RAW_DIR holds one <BAND>.raw per capture: page rows 2384-3195, columns 1160-6039 of the uncompressed
8160 x 10880 RGB8 TIFF, fetched with HTTP byte ranges from the strip offset in each file's own header.
"""
import json
import shutil
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

TASK = "comm-palimpsest-undertext-001"
PAGE_ROWS = (2384, 3196)     # crop rows (page coordinates)
PAGE_COLS = (1160, 6040)     # crop columns (page coordinates)
SCALE = 1.0
# band key -> (file name in RAW_DIR, description for the instruction)
BANDS = [
    ("365nm", "LED365.raw", "365 nm ultraviolet illumination (the parchment fluoresces)"),
    ("445nm", "LED445.raw", "445 nm reflectance"),
    ("470nm", "LED470.raw", "470 nm reflectance"),
    ("505nm", "LED505.raw", "505 nm reflectance"),
    ("530nm", "LED530.raw", "530 nm reflectance"),
    ("570nm", "LED570.raw", "570 nm reflectance"),
    ("617nm", "LED617.raw", "617 nm reflectance"),
    ("625nm", "LED625.raw", "625 nm reflectance"),
    ("700nm", "LED700.raw", "700 nm reflectance"),
    ("735nm", "LED735.raw", "735 nm reflectance"),
    ("870nm", "LED870.raw", "870 nm near-infrared reflectance"),
    ("tungsten", "TNGSTN.raw", "broadband tungsten (visible) illumination"),
    ("raking_blue_left", "RAKBLL.raw", "raking blue light from the left"),
    ("raking_blue_right", "RAKBLR.raw", "raking blue light from the right"),
    ("raking_ir_left", "RAKIRL.raw", "raking near-infrared light from the left"),
    ("raking_ir_right", "RAKIRR.raw", "raking near-infrared light from the right"),
]
# TEI line number on folio column 1 of Hype05r -> label in the crop
LINES = [(7, "L1"), (8, "L2"), (9, "L3")]
ASK = ["L2", "L3"]
SPANS = {"L2": (6, 16), "L3": (15, 22)}  # normalized TEI offsets, end exclusive
NS = {"t": "http://www.tei-c.org/ns/1.0"}


def normalize(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.lower().replace("\u03c2", "\u03c3")
    return "".join(c for c in s if "\u03b1" <= c <= "\u03c9" and c != "\u03c2")


def tei_lines(path):
    """Return {line_no: (text_as_written, flags, zone)} for folio column 1."""
    root = ET.parse(path).getroot()
    zones = {z.get("{http://www.w3.org/XML/1998/namespace}id"): tuple(int(z.get(k)) for k in ("ulx", "uly", "lrx", "lry"))
             for z in root.iter("{http://www.tei-c.org/ns/1.0}zone")}
    body = root.find(".//t:body", NS)
    out, cur, buf, flags = {}, None, [], set()

    def emit():
        if cur is not None:
            out[cur[0]] = ("".join(buf), sorted(flags), zones.get(cur[1]))

    def inner(el):
        if el.text:
            buf.append(el.text)
        for ch in el:
            t = ch.tag.split("}")[1]
            if t not in ("am", "g", "ex"):
                inner(ch)
            if ch.tail:
                buf.append(ch.tail)

    def walk(el):
        nonlocal cur, buf, flags
        tag = el.tag.split("}")[1]
        if tag == "lb":
            emit()
            facs = (el.get("facs") or "").lstrip("#")
            cur = (facs, facs)
            buf, flags = [], set()
            if el.tail:
                buf.append(el.tail)
            return
        if tag in ("unclear", "supplied", "gap", "choice", "sic", "corr", "abbr", "del", "add", "damage", "hi"):
            flags.add(tag)
        if tag == "choice":
            for ch in el:
                if ch.tag.split("}")[1] in ("abbr", "sic"):
                    inner(ch)
        elif tag in ("pc", "am", "g", "ex", "expan", "corr") or (tag == "hi" and el.get("rend") == "margin"):
            pass
        else:
            if el.text:
                buf.append(el.text)
            for ch in el:
                walk(ch)
        if el.tail:
            buf.append(el.tail)

    for ch in body:
        walk(ch)
    emit()
    return out


def load_band(raw_dir, fname):
    h, w = PAGE_ROWS[1] - PAGE_ROWS[0], PAGE_COLS[1] - PAGE_COLS[0]
    a = np.fromfile(raw_dir / fname, dtype=np.uint8).reshape(h, w, 3).astype(np.float32).mean(axis=2)
    return Image.fromarray(np.round(a).astype(np.uint8))


def main():
    out = Path(sys.argv[1]) / TASK
    raw_dir = Path(sys.argv[2])
    tei = Path(sys.argv[3])
    tools = Path(__file__).resolve().parent
    if out.exists():
        raise FileExistsError(out)
    (out / "environment" / "assets" / "bands").mkdir(parents=True)
    (out / "solution").mkdir()
    (out / "tests").mkdir()
    (out / "authoring").mkdir()

    # ---------- media
    sizes = set()
    for key, fname, _ in BANDS:
        img = load_band(raw_dir, fname)
        sizes.add(img.size)
        img.save(out / "environment" / "assets" / "bands" / f"band_{key}.png", optimize=True)
    assert len(sizes) == 1
    W, H = sizes.pop()

    # ---------- ground truth
    lines = tei_lines(tei)
    gt_lines, rows = {}, {}
    for n, lab in LINES:
        text, flags, zone = lines[f"zHype05r_138r-135v1_{n:02d}"]
        ulx, uly, lrx, lry = zone
        y0 = max(0, round((uly - PAGE_ROWS[0]) * SCALE))
        y1 = min(H, round((lry - PAGE_ROWS[0]) * SCALE))
        x0 = max(0, round((ulx - PAGE_COLS[0]) * SCALE))
        x1 = min(W, round((lrx - PAGE_COLS[0]) * SCALE))
        rows[lab] = (y0, y1, x0, x1)
        if lab in ASK:
            assert not flags, (lab, flags)
            start, stop = SPANS[lab]
            word = normalize(text)[start:stop]
            reading = {"L2": "ψηφίσασθαι", "L3": "τούτους"}[lab]
            assert normalize(reading) == word
            gt_lines[lab] = {"normalized": word, "reading": reading,
                             "tei_line": n, "tei_zone": list(zone)}
    gt = {"task_id": TASK, "lines": gt_lines,
          "normalization": "NFD, drop Mn, whitespace and punctuation, lowercase, final sigma->sigma, exact match",
          "source": {"tei": tei.name, "folio": "138r-135v (Hyperides leaf Hype05r)",
                     "crop_page_rows": list(PAGE_ROWS), "crop_page_cols": list(PAGE_COLS), "scale": SCALE}}
    (out / "tests" / "gt.json").write_text(json.dumps(gt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Use the checked-in specification and verifier for this crop.
    for name in ("instruction.md", "task.toml", "environment/Dockerfile",
                 "tests/evaluate.py", "tests/test.sh", "NOTICE"):
        shutil.copy(tools.parent / name, out / name)

    # ---------- solution
    ans = {k: v["reading"] for k, v in gt_lines.items()}
    (out / "solution" / "solve.sh").write_text(
        "#!/usr/bin/env bash\n# Oracle: writes the published readings of the requested spans.\nset -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\nmkdir -p "$workspace"\n'
        f"cat > \"$workspace/answer.json\" <<'EOF'\n{json.dumps(ans, ensure_ascii=False)}\nEOF\n", encoding="utf-8")

    for p in (out / "solution" / "solve.sh", out / "tests" / "test.sh"):
        p.chmod(0o755)

    # ---------- authoring
    shutil.copy(Path(__file__).resolve(), out / "authoring" / "make_palim_task.py")
    print(json.dumps({"size": [W, H], "lines": {k: (v["normalized"], len(v["normalized"])) for k, v in gt_lines.items()},
                      "rows": rows}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
