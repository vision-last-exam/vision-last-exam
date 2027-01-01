"""Rebuild the task, compare every public pixel and render an offline review sheet."""

import sys, tempfile, json, base64
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from build import build, read

root = Path(__file__).resolve().parents[1]
assets = root / "environment/assets"
a, b, output = map(Path, sys.argv[1:])
with tempfile.TemporaryDirectory() as d:
    t = Path(d)
    build(a, b, t)
    for p in (t / "environment/assets").rglob("*.png"):
        assert np.array_equal(
            np.asarray(Image.open(p)), np.asarray(Image.open(root / p.relative_to(t)))
        )
    for name in ("tests/gt.json", "environment/assets/manifest.json"):
        assert json.loads((t / name).read_bytes()) == json.loads(
            (root / name).read_bytes()
        )

labels = read(b, "589a18386dd759d0dbf81d3d0d76a0b59a2bcf5c3b55f0ca96c5eda6839194d0")
m = json.loads((assets / "manifest.json").read_bytes())
gt = json.loads((root / "tests/gt.json").read_bytes())
html = [
    """<!doctype html><meta charset=utf-8><title>SNEMI3D profile audit</title>
<style>body{background:#121820;color:white;font:17px system-ui;margin:2em}svg{width:180px;margin:2px}path{fill:none;stroke:#51ffcd;stroke-width:0.8}text{fill:white;font:7px monospace;stroke:black;stroke-width:2;paint-order:stroke}summary,label{cursor:pointer}summary{padding:.6em}label{display:block;position:sticky;top:0;background:#24374c;padding:.7em}body:has(input:checked) path{display:none}</style>
<h1>SNEMI3D profile audit</h1><p>Each panel follows one expert instance in a fixed field of view. Section 09 contains the query. IDs refer to sections 00 and 18. Source: Arganda-Carreras et al., doi:10.5281/zenodo.7142003, CC BY 4.0. Crops and annotation outlines.</p><label><input type=checkbox> Hide outlines</label>"""
]
for field, z, x, y in [
    ("northwest", 0, 0, 0),
    ("center", 40, 256, 256),
    ("southeast", 81, 512, 512),
]:
    lab = labels[z : z + 19, y : y + 512, x : x + 512]
    for q, (u, v) in m[field].items():
        mask = lab == lab[9, v, u]
        for j, k in zip((0, 18), gt[q]):
            assert np.array_equal(
                mask[j],
                np.asarray(Image.open(assets / field / f"anchor-{j:02d}.png")) == k,
            )
        _, ys, xs = np.where(mask)
        s = max(92, int(np.ptp(ys)) + 32, int(np.ptp(xs)) + 32)
        left = max(0, int(xs.min() + xs.max() - s) // 2)
        top = max(0, int(ys.min() + ys.max() - s) // 2)
        html.append(f'<details id="{q}"><summary>{q} · {field} · {gt[q]}</summary>')
        for j, r in enumerate(mask):
            box = (left, top, left + s, top + s)
            raw = np.asarray(Image.open(assets / field / f"{j:02d}.png").crop(box))
            png = base64.b64encode(cv2.imencode(".png", raw)[1]).decode()
            html.append(
                f'<svg viewBox="0 0 {s} {s}"><image href="data:image/png;base64,{png}" width="{s}" height="{s}"/>'
            )
            for line in cv2.findContours(
                r.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
            )[0]:
                points = " ".join(
                    f"{int(a) - left + 0.5},{int(b) - top + 0.5}" for a, b in line[:, 0]
                )
                html.append(f'<path d="M{points}Z"/>')
            if j == 9:
                html.append(
                    f'<circle cx="{u - left + 0.5}" cy="{v - top + 0.5}" r="1.6" fill="orange"/>'
                )
            html.append(f'<text x="3" y="9">{j:02d}</text></svg>')
        html.append("</details>")
output.write_text("".join(html), encoding="utf8")
print("All raw images, query coordinates and endpoint masks verified.")
