import numpy as np
from PIL import Image
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "environment" / "assets"
AUTH = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1600, 1200
F = 1800.0
CX, CY = 800.0, 600.0
R = 0.045
L = 0.072
PITCH_X = 0.008
N_TEETH = 16
N_SLOTS = 48
PIN_R = 0.0012
SEED = 2026122707
HEX = "0123456789ABCDEF"

rng = np.random.default_rng(SEED)
valid_slots = [k for k in range(N_SLOTS) if abs(np.sin(2 * np.pi * k / N_SLOTS)) >= 0.45]
chosen_slots = sorted(rng.choice(valid_slots, size=28, replace=False).tolist())
pins = []
for k in chosen_slots:
    t = int(rng.integers(1, N_TEETH + 1))
    pins.append((t, int(k)))
pins.sort(key=lambda x: x[1])
first6 = pins[:6]
code = "".join(HEX[t - 1] for t, k in first6)
print("pins count", len(pins), "first6", first6, "code", code)

pin_xyz = []
for t, k in pins:
    xt = (t - 8.5) * PITCH_X
    a = 2 * np.pi * k / N_SLOTS
    pin_xyz.append(np.array([xt, R * np.cos(a), R * np.sin(a)], dtype=np.float64))
pin_xyz = np.array(pin_xyz)

CAMS = [
    (np.array([0.0, 0.0, 0.30]), np.array([1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, -1.0])),
    (np.array([0.0, 0.0, -0.30]), np.array([-1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0]), np.array([0.0, 0.0, 1.0])),
]

def render(cam_idx):
    C, right, down, fwd = CAMS[cam_idx]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
    u = xx + 0.5
    v = yy + 0.5
    dx_r = (u - CX) / F
    dy_d = (v - CY) / F
    D = fwd[None, None, :] + dx_r[..., None] * right[None, None, :] + dy_d[..., None] * down[None, None, :]
    dx = D[..., 0]; dy = D[..., 1]; dz = D[..., 2]
    A = dy * dy + dz * dz
    B = 2 * (C[1] * dy + C[2] * dz)
    Cq = C[1] ** 2 + C[2] ** 2 - R * R
    disc = B * B - 4 * A * Cq
    hit = (disc > 0) & (A > 1e-12)
    sq = np.sqrt(np.maximum(disc, 0))
    t1 = (-B - sq) / (2 * np.maximum(A, 1e-12))
    t2 = (-B + sq) / (2 * np.maximum(A, 1e-12))
    t = np.where(t1 > 1e-6, t1, t2)
    P = C[None, None, :] + t[..., None] * D
    hit &= (np.abs(P[..., 0]) <= L) & (t > 0)

    img = np.zeros((H, W, 3), dtype=np.float64)
    bg_top = np.array([16.0, 13.0, 11.0])
    bg_bot = np.array([34.0, 24.0, 17.0])
    ty = (yy / (H - 1))[..., None]
    img[:] = bg_top * (1 - ty) + bg_bot * ty
    img += (6.0 * np.exp(-((yy - 955.0) / 40.0) ** 2))[..., None] * np.array([1.0, 0.8, 0.6])

    px = P[..., 0]; py = P[..., 1]; pz = P[..., 2]
    ny = py / R; nz = pz / R
    nx = np.zeros_like(ny)
    nvec = np.stack([nx, ny, nz], axis=-1)
    V = C[None, None, :] - P
    V /= np.linalg.norm(V, axis=-1, keepdims=True) + 1e-12
    L1 = np.array([-0.35, 0.75, 0.55]); L1 /= np.linalg.norm(L1)
    L2 = np.array([0.30, 0.35, -0.65]); L2 /= np.linalg.norm(L2)
    d1 = np.clip(nvec @ L1, 0, 1)
    d2 = np.clip(nvec @ L2, 0, 1)
    H1 = L1[None, None, :] + V; H1 /= np.linalg.norm(H1, axis=-1, keepdims=True) + 1e-12
    H2 = L2[None, None, :] + V; H2 /= np.linalg.norm(H2, axis=-1, keepdims=True) + 1e-12
    s1 = np.clip(np.sum(nvec * H1, axis=-1), 0, 1) ** 36
    s2 = np.clip(np.sum(nvec * H2, axis=-1), 0, 1) ** 36
    streak = 0.5 + 0.5 * np.sin(px * 2600.0 + 0.8 * np.sin(ny * 9.0) + 1.7 * nz)
    base = np.array([196.0, 156.0, 76.0])
    shade = 0.22 + 0.62 * d1 + 0.28 * d2 + 0.08 * streak
    col = base[None, None, :] * shade[..., None]
    spec = (28.0 * s1 + 14.0 * s2)[..., None] * np.array([1.0, 0.88, 0.62])
    col = col + spec
    endmask = (np.abs(px) > L - 0.004)[..., None]
    col = np.where(endmask, col * np.array([0.88, 0.82, 0.72]), col)
    col = np.clip(col, 0, 225)

    for pc in pin_xyz:
        d2p = (px - pc[0]) ** 2 + (py - pc[1]) ** 2 + (pz - pc[2]) ** 2
        on_pin = hit & (d2p <= PIN_R * PIN_R)
        if on_pin.any():
            rr = np.sqrt(np.maximum(d2p, 0)) / PIN_R
            pin_col = np.array([255.0, 247.0, 214.0])[None, None, :] * (1.0 - 0.18 * np.clip(rr, 0, 1)[..., None] ** 2)
            col = np.where(on_pin[..., None], pin_col, col)

    img = np.where(hit[..., None], col, img)
    img += rng.normal(0, 1.4, (H, W, 1))
    return np.clip(img, 0, 255).astype(np.uint8)

for i in range(2):
    arr = render(i)
    Image.fromarray(arr, "RGB").save(OUT / f"musicbox_{i+1}.png", optimize=True)
    print("saved", OUT / f"musicbox_{i+1}.png", (OUT / f"musicbox_{i+1}.png").stat().st_size)
(AUTH / "reference_meta.txt").write_text(f"code={code}\npins={pins}\n", encoding="utf-8")
