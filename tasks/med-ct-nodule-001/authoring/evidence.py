"""Generate the review sheet directly from the release PNGs. Requires Pillow >= 10.1."""
from pathlib import Path
import json
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
task = HERE.parent
vol = np.stack([np.asarray(Image.open(p), dtype=np.int32) - 32768
                for p in sorted((task / "environment/assets").glob("z_*.png"))])
x, y, z = json.loads((task / "tests/expected.json").read_text())["nodule_xyz"]
dx, _, dz = json.loads((HERE / "provenance.json").read_text())["spacing_xyz_mm"]
canvas = Image.new("RGB", (1240, 1290), "#111b25")
draw = ImageDraw.Draw(canvas)
mint = "#75e4cb"


def text(x, y, value, size=18, color="white"):
    draw.text((x, y), value, font=ImageFont.load_default(size=size), fill=color)


def window(a, w, h=None):
    pixels = np.clip((a + 1000) * (255 / 1400), 0, 255).astype(np.uint8)
    return Image.fromarray(pixels).resize((w, h or w), Image.Resampling.BILINEAR)


text(24, 15, "Thoracic CT    /    Four-reader localization", 29)
text(24, 58, f"Reference ({x}, {y}, {z})    |    {dx:g} mm/px    |    {dz:g} mm/section    |    display range -1000 to 400 HU", 18, mint)
for i, (sl, label) in enumerate([(vol[z], f"Axial    z = {z}"),
                                  (vol[max(0,z-6):z+7].max(0), "13-section maximum projection")]):
    u = 24 + 404*i
    canvas.paste(window(sl,384), (u,120))
    text(u,91,label)
    draw.rectangle((u+x-18,120+y-18,u+x+18,120+y+18), outline=mint, width=2)
text(832,91,"Axial detail    /    36 pixels")
canvas.paste(window(vol[z,y-18:y+18,x-18:x+18],384),(832,120))
for i in range(7):
    k = z + (i-3)*max(1,round(1/dz))
    u = 24 + i*172
    text(u,527,f"z = {k}",17,mint)
    canvas.paste(window(vol[k,y-18:y+18,x-18:x+18],160),(u,555))
# Display-only streak reduction. Retain every axial sample.
sm = ndi.gaussian_filter(vol.astype(np.float32), (0, 1.35, .75))
for i, (mat,label) in enumerate([
        (sm[z-6:z+7, y-1:y+2, x-24:x+24].max(1), f"Coronal    y = {y} +/- 1"),
        (sm[z-6:z+7, y-24:y+24, x-1:x+2].max(2), f"Sagittal    x = {x} +/- 1"),
        (sm[z-2:z+3,y-30:y+30,x-30:x+30].max(0),"Axial    /    local projection")]):
    u=24+i*404
    text(u,744,label,18,mint)
    h=190
    w=round(h * mat.shape[1]*dx/(mat.shape[0]*dz)) if i<2 else h
    canvas.paste(window(mat,w,h),(u+(384-w)//2,775))
text(24,974,"Lower panels only    /    Gaussian smoothing in y, x (1.35, 0.75 px). Orthogonal views use physical scale, z increases downward.",15)
for i, (u,v,k,label) in enumerate([
        (x,y,z,"Target    /    z 20-24"),
        (46,149,15,"Reader non-nodule    /    z 13-17"),
        (275,223,17,"Small distractor    /    z 15-19")]):
    left = 24 + i*404
    text(left,1010,label,17,mint)
    series = sm[k-2:k+3,v-22:v+22,u-22:u+22]
    for j in range(5):
        canvas.paste(window(series[j],121),(left+(j%3)*130,1042+(j//3)*123))
    canvas.paste(window(series.max(0),121),(left+260,1165))
    text(left+264,1166,"MIP",14,mint)
canvas.save(HERE / "evidence_crops.png")
