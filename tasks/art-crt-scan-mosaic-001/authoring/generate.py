import numpy as np
import cv2
from PIL import Image, ImageDraw
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parents[1] / "environment" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
import shutil


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


FFMPEG = find_ffmpeg()

W, H = 800, 600
CW, CH = 640, 480
SCREEN_X0, SCREEN_Y0 = 80.0, 60.0
CX, CY = 400.0, 300.0
K1 = -0.10
R_NORM = 400.0
FPS = 500
NFRAMES = 250
BAND_H = CH // 10  # 48
CODE = "R8T2K5"

FONT3x5 = {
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
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["101", "111", "111", "111", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "111", "011"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
}


def render_card():
    im = Image.new("RGB", (CW, CH), (12, 20, 32))
    dr = ImageDraw.Draw(im)
    # subtle vertical gradient background
    for y in range(CH):
        t = y / (CH - 1)
        col = (int(10 + 8 * t), int(18 + 10 * t), int(30 + 14 * t))
        dr.line([(0, y), (CW, y)], fill=col)
    # decorative art-deco frame
    dr.rectangle([20, 16, CW - 21, CH - 17], outline=(28, 112, 128), width=6)
    dr.rectangle([34, 30, CW - 35, CH - 31], outline=(168, 104, 44), width=3)
    for x0, y0 in [(20, 16), (CW - 68, 16), (20, CH - 64), (CW - 68, CH - 64)]:
        dr.rectangle([x0, y0, x0 + 48, y0 + 48], outline=(28, 112, 128), width=4)
    # top and bottom decorative stripes
    dr.rectangle([70, 58, CW - 71, 78], fill=(28, 96, 112))
    dr.rectangle([70, 84, CW - 71, 88], fill=(170, 108, 46))
    dr.rectangle([70, 396, CW - 71, 416], fill=(28, 96, 112))
    dr.rectangle([70, 390, CW - 71, 394], fill=(170, 108, 46))
    for x in range(80, CW - 80, 40):
        dr.rectangle([x, 70, x + 20, 76], fill=(170, 124, 52))
    for x in range(80, CW - 80, 40):
        dr.rectangle([x, 402, x + 20, 408], fill=(170, 124, 52))
    # faint concentric circles behind code
    dr.ellipse([CX - 210, CY - 210, CX + 210, CY + 210], outline=(26, 54, 70), width=3)
    dr.ellipse([CX - 178, CY - 178, CX + 178, CY + 178], outline=(26, 54, 70), width=2)
    # corner diamonds
    for cx0, cy0 in [(56, 34), (CW - 57, 34), (56, CH - 35), (CW - 57, CH - 35)]:
        dr.polygon([(cx0, cy0 - 10), (cx0 + 10, cy0), (cx0, cy0 + 10), (cx0 - 10, cy0)], fill=(168, 104, 44))

    # 3x5 bitmap code, each cell 28 px, inter-char gap 16 px
    cell = 28
    gap = 16
    glyph_w = 3 * cell
    glyph_h = 5 * cell
    total_w = 6 * glyph_w + 5 * gap
    x0 = (CW - total_w) // 2
    y0 = 172
    txt_col = (250, 244, 222)
    for i, ch in enumerate(CODE):
        pat = FONT3x5[ch]
        gx = x0 + i * (glyph_w + gap)
        for r in range(5):
            for c in range(3):
                if pat[r][c] == "1":
                    dr.rectangle([gx + c * cell, y0 + r * cell, gx + (c + 1) * cell - 1, y0 + (r + 1) * cell - 1], fill=txt_col)
    arr = np.asarray(im, dtype=np.float32)
    return arr


def build_precomputed_maps():
    # image pixel centre coordinates (continuous, with pixel centres at ix+0.5)
    iy, ix = np.mgrid[0:H, 0:W]
    xd = (ix + 0.5 - CX) / R_NORM
    yd = (iy + 0.5 - CY) / R_NORM
    rd = np.sqrt(xd * xd + yd * yd)
    near = rd < 0.82
    ru = np.where(near, rd, 0.0)
    rd_s = np.where(near, rd, 0.0)
    for _ in range(12):
        f = ru * (1.0 + K1 * ru * ru) - rd_s
        df = 1.0 + 3.0 * K1 * ru * ru
        ru = np.clip(ru - f / np.maximum(df, 1e-6), 0.0, 1.8)
    scale = np.ones_like(rd)
    nz = near & (rd > 1e-9)
    scale[nz] = ru[nz] / rd[nz]
    sx = CX + xd * scale * R_NORM
    sy = CY + yd * scale * R_NORM
    cu = sx - SCREEN_X0
    cv = sy - SCREEN_Y0
    valid = (cu >= 0) & (cu < CW) & (cv >= 0) & (cv < CH)
    # bilinear sampling on canvas with pixel centres at u+0.5 -> array index = cu-0.5
    ax = cu - 0.5
    ay = cv - 0.5
    x0 = np.floor(ax).astype(np.int32)
    y0 = np.floor(ay).astype(np.int32)
    fx = (ax - x0).astype(np.float32)
    fy = (ay - y0).astype(np.float32)
    x0c = np.clip(x0, 0, CW - 2)
    y0c = np.clip(y0, 0, CH - 2)
    return valid, cu, cv, x0c, y0c, fx, fy


def sample_bilinear(canvas, idx):
    yy, xx = idx
    x0, y0, fx, fy = xx
    c00 = canvas[y0, x0]
    c10 = canvas[y0, x0 + 1]
    c01 = canvas[y0 + 1, x0]
    c11 = canvas[y0 + 1, x0 + 1]
    return (c00 * (1 - fx)[..., None] + c10 * fx[..., None]) * (1 - fy)[..., None] + \
           (c01 * (1 - fx)[..., None] + c11 * fx[..., None]) * fy[..., None]


rng = np.random.default_rng(2026122703)
card = render_card()
valid, cu, cv, x0c, y0c, fx, fy = build_precomputed_maps()
ys, xs = np.where(valid)
idx = (ys, (x0c[valid], y0c[valid], fx[valid], fy[valid]))
cu_v, cv_v = cu[valid], cv[valid]

# precompute per-band base frames
bases = {}
for b in range(10):
    band = np.zeros_like(card)
    band[b * BAND_H:(b + 1) * BAND_H] = card[b * BAND_H:(b + 1) * BAND_H]
    vals = sample_bilinear(band, idx)
    frame = np.zeros((H, W, 3), dtype=np.float32)
    frame[:] = np.array([5, 6, 8], dtype=np.float32)
    frame[ys, xs] = vals
    bases[b] = frame

# vignette multiplier on frame
yy, xx = np.mgrid[0:H, 0:W]
rn = np.sqrt(((xx + 0.5 - CX) / 500.0) ** 2 + ((yy + 0.5 - CY) / 500.0) ** 2)
vign = np.clip(1.0 - 0.18 * rn ** 2, 0.75, 1.0).astype(np.float32)

tmp = OUT / "crt_mp4v.mp4"
vw = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
for f in range(NFRAMES):
    b = f % 10
    frame = bases[b] * vign[..., None]
    frame += rng.normal(0, 1.6, (H, W, 1)).astype(np.float32)
    frame = np.clip(frame, 0, 255).astype(np.uint8)
    # BGR for OpenCV
    vw.write(frame[..., ::-1])
vw.release()
out = OUT / "crt_scan.mp4"
if FFMPEG:
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp),
           "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p",
           "-r", str(FPS), "-movflags", "+faststart", "-an", str(out)]
    subprocess.run(cmd, check=True)
    tmp.unlink()
else:
    tmp.replace(out)
Image.fromarray(card.astype(np.uint8), "RGB").save(Path(__file__).resolve().parent / "title_card_reference.png")
print("saved", out, out.stat().st_size, "frames", NFRAMES, "fps", FPS)
