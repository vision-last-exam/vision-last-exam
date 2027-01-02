"""Print an SVG of the competing anchor matches with the measured Moon and star centres."""

from pathlib import Path
import base64
from alternatives import rivals, F, m
import numpy as np

rows = sorted(
    [r for r in rivals() if r["nearest"] is not None], key=lambda r: r["nearest"]
)
print(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 5400 3150">'
)
print('<rect width="100%" height="100%" fill="#14232e"/>')
for i, f in enumerate(F):
    shift = i * 2700
    print(f'<g transform="translate({shift},0)">')
    print(
        f'<image width="2650" height="2650" href="data:image/png;base64,{base64.b64encode((Path("environment/assets") / f["filename"]).read_bytes()).decode()}"/>'
    )
    x, y = np.array(m[i]) + f["principal"]
    print(
        f'<circle cx="{x}" cy="{y}" r="160" fill="none" stroke="white" stroke-width="6"/>'
    )
    for j, color in enumerate(["#4ef6bb", "#ffc574"]):
        item = rows[j]
        a, b = item[f"sensor{i + 1}"]
        print(
            f'<circle cx="{a}" cy="{b}" r="55" fill="none" stroke="{color}" stroke-width="10"/>'
        )
        print(f'<path d="M {a} {b - 55} v -130" stroke="{color}" stroke-width="6"/>')
        print(
            f'<text x="{a}" y="{b - 208}" text-anchor="middle" fill="{color}" font-size="92" font-family="sans-serif">{item["index"]}</text>'
        )
        print(
            f'<text x="105" y="{2810 + 170 * j}" fill="{color}" font-size="83" font-family="sans-serif">{f["filename"]}   /   match {item["index"]}   /   site gap {item["nearest"]:.1f} km</text>'
        )
    print("</g>")
print("</svg>")
