import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "environment" / "assets"
AUTH = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1600, 1200
CODE = "H6D2N9"

FONT = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    "D": ["110", "101", "101", "101", "110"],
    "H": ["101", "101", "111", "101", "101"],
    "N": ["101", "111", "111", "111", "101"],
}

# ---------- build sharp far background ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), dtype=np.float32)
# night gradient
top = np.array([9, 13, 26], dtype=np.float32)
bot = np.array([38, 24, 22], dtype=np.float32)
t = np.clip(yy / 820.0, 0, 1)[..., None]
bg[:] = top * (1 - t) + bot * t
# distant building silhouettes
shapes = Image.new("RGB", (W, H), (0, 0, 0))
dr = ImageDraw.Draw(shapes)
bldg_col = (24, 26, 38)
dr.rectangle([0, 330, 300, 900], fill=bldg_col)
dr.rectangle([1320, 260, 1600, 900], fill=bldg_col)
dr.rectangle([250, 430, 380, 900], fill=(20, 22, 32))
dr.rectangle([1240, 400, 1390, 900], fill=(20, 22, 32))
# scattered out-of-focus light sources (bokeh)
lights = [
    (160, 300, 18, (255, 196, 110)), (240, 520, 12, (120, 200, 255)),
    (90, 700, 14, (255, 120, 120)), (330, 620, 10, (255, 230, 170)),
    (1400, 220, 16, (255, 180, 90)), (1510, 470, 13, (140, 220, 255)),
    (1360, 640, 15, (255, 120, 150)), (1240, 300, 9, (255, 230, 190)),
    (500, 250, 8, (200, 230, 255)), (1100, 230, 9, (255, 210, 160)),
    (70, 470, 10, (255, 210, 160)), (1530, 760, 14, (255, 170, 100)),
]
# sign lightbox panel
SX0, SX1, SY0, SY1 = 400, 1200, 470, 730
dr.rectangle([SX0 - 10, SY0 - 10, SX1 + 9, SY1 + 9], fill=(26, 22, 18))
dr.rectangle([SX0, SY0, SX1 - 1, SY1 - 1], fill=(238, 226, 198))
# decorative inner border line and corner blocks
dr.rectangle([SX0 + 18, SY0 + 18, SX1 - 19, SY1 - 19], outline=(150, 105, 55), width=5)
# block text
cell = 30
gap = 20
glyph_w, glyph_h = 3 * cell, 5 * cell
total_w = 6 * glyph_w + 5 * gap
tx0 = SX0 + (SX1 - SX0 - total_w) // 2
ty0 = SY0 + (SY1 - SY0 - glyph_h) // 2
txt_col = (20, 22, 30)
for i, ch in enumerate(CODE):
    pat = FONT[ch]
    gx = tx0 + i * (glyph_w + gap)
    for r in range(5):
        for c in range(3):
            if pat[r][c] == "1":
                dr.rectangle([gx + c * cell, ty0 + r * cell, gx + (c + 1) * cell - 1, ty0 + (r + 1) * cell - 1], fill=txt_col)

sh = np.asarray(shapes, dtype=np.float32)
# composite buildings and lights additively-ish over gradient (black pixels transparent)
mask_nonzero = (sh.sum(axis=2) > 0)[..., None]
bg = np.where(mask_nonzero, sh, bg)

# add glowing circular lights (small disks; after PSF become polygonal bokeh)
lights_img = np.zeros((H, W, 3), dtype=np.float32)
for lx, ly, rad, col in lights:
    m = (xx - lx) ** 2 + (yy - ly) ** 2 <= rad * rad
    lights_img[m] = np.array(col, dtype=np.float32)
# add small window lights on buildings
for bx in range(30, 290, 36):
    for by in range(370, 860, 55):
        lights_img[by:by+14, bx:bx+18] = np.array([255, 220, 150], dtype=np.float32)
for bx in range(1350, 1590, 38):
    for by in range(300, 860, 58):
        lights_img[by:by+13, bx:bx+17] = np.array([210, 230, 255], dtype=np.float32)
bg = np.clip(bg + lights_img, 0, 255)


# ---------- polygon PSF ----------
def poly_kernel(N, R, phi_deg, ss=4):
    Rpad = int(np.ceil(R)) + 3
    size = 2 * Rpad + 1
    offs = np.arange(size, dtype=np.float64) - Rpad
    k = np.zeros((size, size), dtype=np.float64)
    verts = []
    for j in range(N):
        a = np.deg2rad(phi_deg) + 2 * np.pi * j / N
        verts.append((R * np.cos(a), R * np.sin(a)))
    # supersample
    sub = (np.arange(ss) + 0.5) / ss - 0.5
    for oy in offs:
        for ox in offs:
            cnt = 0
            for sy in sub:
                for sx in sub:
                    px, py = ox + sx, oy + sy
                    inside = True
                    for j in range(N):
                        x1, y1 = verts[j]
                        x2, y2 = verts[(j + 1) % N]
                        # cross product sign for CCW vertices (in y-down coords orientation just consistent inside)
                        cross = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
                        if cross < -1e-9:
                            inside = False
                            break
                    if inside:
                        cnt += 1
            k[int(oy + Rpad), int(ox + Rpad)] = cnt / (ss * ss)
    k /= k.sum()
    return k.astype(np.float32)


def fft_convolve_rgb(img, kernel):
    Hh, Ww = img.shape[:2]
    kh, kw = kernel.shape
    ph, pw = kh // 2, kw // 2
    out = np.zeros_like(img)
    pad = max(kh, kw) + 2
    Hp, Wp = Hh + 2 * pad, Ww + 2 * pad
    kin = np.zeros((Hp, Wp), dtype=np.float32)
    kin[:kh, :kw] = kernel
    kin = np.roll(kin, (-(kh // 2), -(kw // 2)), axis=(0, 1))
    Fk = np.fft.rfft2(kin)
    for c in range(3):
        arr = np.zeros((Hp, Wp), dtype=np.float32)
        arr[pad:pad + Hh, pad:pad + Ww] = img[..., c]
        conv = np.fft.irfft2(np.fft.rfft2(arr) * Fk, s=(Hp, Wp))
        out[..., c] = conv[pad:pad + Hh, pad:pad + Ww]
    return out


def make_photo(N, R, phi, seed):
    rng = np.random.default_rng(seed)
    kernel = poly_kernel(N, R, phi)
    blurred = fft_convolve_rgb(bg, kernel)
    # add sharp foreground railing silhouette (in focus)
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fg)
    rail = (7, 8, 12, 255)
    fd.rectangle([0, 1035, W, 1080], fill=rail)
    for px0 in (70, 360, 730, 1120, 1480):
        fd.rectangle([px0, 930, px0 + 26, H], fill=rail)
    fd.rectangle([0, 1095, W, 1140], fill=rail)
    fg_arr = np.asarray(fg, dtype=np.float32)
    alpha = fg_arr[..., 3:4] / 255.0
    out = blurred * (1 - alpha) + fg_arr[..., :3] * alpha
    out += rng.normal(0, 2.2, (H, W, 1)).astype(np.float32)
    out = np.clip(out, 0, 255).astype(np.uint8)
    return out, kernel


img1, k1 = make_photo(7, 42.0, 10.0, 2026122704)
img2, k2 = make_photo(5, 32.0, 36.0, 2026122705)
Image.fromarray(img1).save(OUT / "bokeh_1.png")
Image.fromarray(img2).save(OUT / "bokeh_2.png")
Image.fromarray(bg.astype(np.uint8)).save(AUTH / "sharp_background_reference.png")
print("saved", (OUT/"bokeh_1.png").stat().st_size, (OUT/"bokeh_2.png").stat().st_size, "kernels", k1.shape, k2.shape)
