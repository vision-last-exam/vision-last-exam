import numpy as np
from PIL import Image
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
OUT = TASK / "authoring"
ASSETS = TASK / "environment" / "assets"
import json
GT = json.loads((TASK / "tests" / "gt.json").read_text(encoding="utf-8"))["code"]
FONT = {
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
    "D": ["110", "101", "101", "101", "110"], "H": ["101", "101", "111", "101", "101"],
    "N": ["101", "111", "111", "111", "101"],
}

def poly_kernel(N, R, phi_deg, ss=8):
    Rpad = int(np.ceil(R)) + 3
    size = 2 * Rpad + 1
    offs = np.arange(size, dtype=np.float64) - Rpad
    k = np.zeros((size, size), dtype=np.float64)
    verts = []
    for j in range(N):
        a = np.deg2rad(phi_deg) + 2 * np.pi * j / N
        verts.append((R * np.cos(a), R * np.sin(a)))
    # vectorized inside test over subpixels
    sub = (np.arange(ss) + 0.5) / ss - 0.5
    sx, sy = np.meshgrid(sub, sub)
    sx = sx.ravel(); sy = sy.ravel()
    for iy, oy in enumerate(offs):
        for ix, ox in enumerate(offs):
            px = ox + sx; py = oy + sy
            inside = np.ones_like(px, dtype=bool)
            for j in range(N):
                x1, y1 = verts[j]; x2, y2 = verts[(j + 1) % N]
                cross = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
                inside &= (cross >= -1e-9)
            k[iy, ix] = inside.mean()
    k /= k.sum()
    return k.astype(np.float32)


def wiener_deconv(img, kernel, lam_rel=0.002):
    Hh, Ww = img.shape[:2]
    kh, kw = kernel.shape
    pad = max(kh, kw) + 2
    Hp, Wp = Hh + 2 * pad, Ww + 2 * pad
    kin = np.zeros((Hp, Wp), dtype=np.float32)
    kin[:kh, :kw] = kernel
    kin = np.roll(kin, (-(kh // 2), -(kw // 2)), axis=(0, 1))
    Fk = np.fft.rfft2(kin)
    lam = lam_rel * float(np.max(np.abs(Fk) ** 2))
    Fk_conj = np.conj(Fk)
    denom = np.abs(Fk) ** 2 + lam
    out = np.zeros_like(img)
    for c in range(3):
        arr = np.zeros((Hp, Wp), dtype=np.float32)
        arr[pad:pad + Hh, pad:pad + Ww] = img[..., c]
        F = np.fft.rfft2(arr)
        rec = np.fft.irfft2(F * Fk_conj / denom, s=(Hp, Wp))
        out[..., c] = rec[pad:pad + Hh, pad:pad + Ww]
    return out


def ocr_block(img, bx0, by0, bx1, by1, cell=30, gap=20, dark_text=True):
    lum = img @ np.array([0.299, 0.587, 0.114])
    roi = lum[by0:by1, bx0:bx1]
    if dark_text:
        mask = roi < 120
    else:
        mask = roi > 128
    # text bbox from mask
    ys, xs = np.where(mask)
    if len(xs) == 0: return "?"
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    bw, bh = x1 - x0, y1 - y0
    c = bh / 5.0
    g = (bw - 18.0 * c) / 5.0
    chars = []
    for i in range(6):
        gx = x0 + i * (3 * c + g)
        rows = []
        for r in range(5):
            row = ""
            for cc in range(3):
                cx0 = int(round(gx + cc * c + c * 0.25)); cx1 = int(round(gx + (cc + 1) * c - c * 0.25))
                cy0 = int(round(y0 + r * c + c * 0.25)); cy1 = int(round(y0 + (r + 1) * c - c * 0.25))
                frac = mask[cy0:cy1, cx0:cx1].mean()
                row += "1" if frac > 0.5 else "0"
            rows.append(row)
        matches = [k for k, pat in FONT.items() if pat == rows]
        chars.append(matches[0] if len(matches) == 1 else "?" + rows[0])
    return "".join(chars)

for idx, (N, R, phi, fname) in enumerate([(7, 42.0, 10.0, "bokeh_1.png"), (5, 32.0, 36.0, "bokeh_2.png")], 1):
    im = np.asarray(Image.open(ASSETS / fname).convert("RGB"), dtype=np.float32)
    ker = poly_kernel(N, R, phi, ss=8)
    rec = wiener_deconv(im, ker, 0.002)
    crop = np.clip(rec[470:730, 400:1200], 0, 255).astype(np.uint8)
    Image.fromarray(crop).save(OUT / f"deconv_sign_{idx}.png")
    code = ocr_block(rec, 430, 500, 1170, 700, dark_text=True)
    print(json.dumps({"image": fname, "decoded": code, "gt": GT, "match": code == GT}))
    if code != GT:
        raise SystemExit(1)
