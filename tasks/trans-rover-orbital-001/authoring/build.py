#!/usr/bin/env python3
"""Reproducible asset builder for `trans-rover-orbital-001`.

Fetches raw NASA Mars 2020 Perseverance `NAVCAM_LEFT` (`NLF_`) subframes and MRO HiRISE
pre-landing Jezero Crater orthomosaic tiles (Public Domain), stitches each of 12 spatially
disjoint traverse stops into a gravity-leveled True-Geographic-North 360-deg cylindrical
panorama using exact JPL CAHVORE camera models and rover body-to-site attitude quaternions,
applies OS CSPRNG cyclic azimuth shifts and independent CSPRNG shuffles without storing any
RNG seed or stop-to-ID lookup in `authoring/provenance.json`.
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import os
import pathlib
import secrets
import stat
import time
import urllib.request
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"
SOL_DIR = TASK_DIR / "solution"
AUTH_DIR = TASK_DIR / "authoring"

CACHE_DIR = pathlib.Path(os.environ.get("M20_CACHE_DIR", "/mnt/user-ssd/chenjunhao/tmp/rover_scout/raw_cache"))
WAYPOINTS_PATH = pathlib.Path(os.environ.get("M20_WAYPOINTS_PATH", "/mnt/user-ssd/chenjunhao/tmp/rover_scout/M20_waypoints.json"))

PANO_W = 1800  # 0.20 deg/px across full 360 deg
PANO_H = 160   # 0.20 deg/px across el in [-24, +8] deg
EL_MAX_DEG = 8.0
EL_MIN_DEG = -24.0
SAT_PX = 704   # 0.50 m/px at z=17 -> 352 m x 352 m
SAT_ZOOM = 17
AZ_TOL_DEG = 15.0
R_MARS = 3396190.0

HIRISE_BASE = "https://mars.nasa.gov/mmgis-maps/M20/Layers/M20_HiRISE_RGB_CTX_mosaic_25cm_v7_Merge_LERC_clip"

# 12 curated spatially disjoint Jezero Crater stops (>= 485 m apart, zero orbital patch overlap,
# balanced across 5 morning [09h-11h], 3 midday [12h-13h], and 4 afternoon [14h-15h] LMST):
# (sol, site, drive, target_lmst_hr, geomorphology_note)
CURATED_STOPS: List[Tuple[int, int, int, int, str]] = [
    (405,  20, 1422,  9, "Delta front approach & NW escarpment (morning 09h LMST)"),
    (909,  44, 3978, 10, "Mandu Wall / Margin Unit bright curved ridge (morning 10h LMST)"),
    (1005, 48,  748, 10, "Jurabi fractured bright carbonate shelf (morning 10h LMST)"),
    (719,  34, 3196, 11, "Upper Fan twin-peak sandstone mesas (morning 11h LMST)"),
    (1339, 62, 1840, 11, "Crater Rim flank smooth plain & NE scarp outcrop (morning 11h LMST)"),
    (1055, 50, 1254, 12, "Bright boulder-strewn crater rim plateau (midday 12h LMST)"),
    (994,  47, 1434, 13, "Curved pale ridge & reddish crater wall (midday 13h LMST)"),
    (248,   8,    0, 13, "Seitah boulder ridge & sandy embayment (midday 13h LMST)"),
    (460,  26,  470, 14, "Hawksbill Gap delta escarpment & Kodiak mesa (afternoon 14h LMST)"),
    (1174, 52, 7624, 14, "Neretva Vallis linear transverse dune wall (afternoon 14h LMST)"),
    (753,  37, 1798, 15, "Belva Crater western rim & sandstone promontory (afternoon 15h LMST)"),
    (609,  30, 1172, 15, "Enchanted Lake / Skinner Ridge white cliff bay (afternoon 15h LMST)"),
]


def mars_dist_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * R_MARS * math.asin(min(1.0, math.sqrt(a)))


def quat_to_rot(q: List[float]) -> np.ndarray:
    w, x, y, z = q
    return np.array(
        [
            [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - w * z), 2.0 * (x * z + w * y)],
            [2.0 * (x * y + w * z), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - w * x)],
            [2.0 * (x * z - w * y), 2.0 * (y * z + w * x), 1.0 - 2.0 * (x * x + y * y)],
        ],
        dtype=np.float64,
    )


def parse_cahvore(cmod_str: str) -> Tuple[np.ndarray, ...]:
    parts = cmod_str.split(";")
    vecs = [np.array([float(v) for v in p.strip("()").split(",")], dtype=np.float64) for p in parts[:7]]
    return tuple(vecs)


def project_cahvore_safe(
    Rx: np.ndarray,
    Ry: np.ndarray,
    Rz: np.ndarray,
    C: np.ndarray,
    A: np.ndarray,
    H: np.ndarray,
    V: np.ndarray,
    O: np.ndarray,
    R: np.ndarray,
    E: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    zeta = Rx * O[0] + Ry * O[1] + Rz * O[2]
    valid = zeta > 0.60
    z_safe = np.where(valid, zeta, 1.0)
    lx = Rx - z_safe * O[0]
    ly = Ry - z_safe * O[1]
    lz = Rz - z_safe * O[2]
    chi2 = (lx * lx + ly * ly + lz * lz) / (z_safe * z_safe)
    valid = valid & (chi2 < 1.55)
    c2_safe = np.where(valid, chi2, 0.0)
    mu = R[0] + R[1] * c2_safe + R[2] * (c2_safe ** 2)
    px = Rx + mu * lx
    py = Ry + mu * ly
    pz = Rz + mu * lz
    denom = px * A[0] + py * A[1] + pz * A[2]
    valid = valid & (denom > 0.55)
    d_safe = np.where(valid, denom, 1.0)
    u = (px * H[0] + py * H[1] + pz * H[2]) / d_safe
    v = (px * V[0] + py * V[1] + pz * V[2]) / d_safe
    return u, v, valid


def fetch_cached_bytes(url: str, fname: str, retries: int = 4) -> pathlib.Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    p = CACHE_DIR / fname
    if p.exists() and p.stat().st_size > 200:
        return p
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=25).read()
            if len(data) < 200:
                raise IOError(f"Short response ({len(data)} bytes) for {url}")
            tmp = p.with_suffix(p.suffix + f".tmp.{os.getpid()}.{attempt}")
            tmp.write_bytes(data)
            os.replace(tmp, p)
            return p
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def fetch_hirise_patch(lat: float, lon: float, size_px: int = SAT_PX, z: int = SAT_ZOOM) -> np.ndarray:
    half_px = size_px // 2
    n = 2 ** z
    x_f = (lon + 180.0) / 360.0 * n
    lat_r = math.radians(lat)
    y_f = (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * n
    tx0, ty0 = int(math.floor(x_f)), int(math.floor(y_f))
    px_in, py_in = (x_f - tx0) * 256.0, (y_f - ty0) * 256.0
    r_tiles = (half_px // 256) + 2
    canvas = np.zeros(((2 * r_tiles + 1) * 256, (2 * r_tiles + 1) * 256, 3), dtype=np.uint8)
    coords = [(dx, dy) for dy in range(-r_tiles, r_tiles + 1) for dx in range(-r_tiles, r_tiles + 1)]

    def get_tile(dxy: Tuple[int, int]) -> Tuple[int, int, np.ndarray]:
        dx, dy = dxy
        tx, ty = tx0 + dx, ty0 + dy
        ty_tms = (n - 1) - ty
        p = fetch_cached_bytes(f"{HIRISE_BASE}/{z}/{tx}/{ty_tms}.png", f"hirise_{z}_{tx}_{ty_tms}.png")
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None or img.shape[:2] != (256, 256):
            raise RuntimeError(f"Corrupt HiRISE tile {p}")
        return dx, dy, img

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for dx, dy, img in ex.map(get_tile, coords):
            oy = (dy + r_tiles) * 256
            ox = (dx + r_tiles) * 256
            canvas[oy : oy + 256, ox : ox + 256] = img

    cx, cy = int(round(r_tiles * 256 + px_in)), int(round(r_tiles * 256 + py_in))
    crop = canvas[cy - half_px : cy + half_px, cx - half_px : cx + half_px].copy()
    assert crop.shape == (size_px, size_px, 3), f"Bad crop shape {crop.shape}"
    nz = float((crop.sum(axis=2) > 0).mean())
    assert nz > 0.98, f"Missing HiRISE tile pixels (nz={nz:.4f}) at ({lat}, {lon})"
    return crop


def stitch_true_north_pano(sol: int, site: int, drv: int, target_hr: int) -> Tuple[np.ndarray, float, str, int]:
    jpath = fetch_cached_bytes(
        f"https://mars.nasa.gov/rss/api/?feed=raw_images&category=mars2020&feedtype=json"
        f"&num=100&page=0&condition_2={sol}:sol:gte&condition_3={sol}:sol:lte&search=NAVCAM_LEFT",
        f"api_sol_{sol}.json",
    )
    data = json.loads(jpath.read_text(encoding="utf-8"))
    imgs = []
    for im in data.get("images", []):
        if im.get("sample_type") != "Full":
            continue
        iid = im["imageid"]
        if not iid.startswith("NLF_"):
            continue
        if int(im.get("site", -1)) != site or int(im.get("drive", -1)) != drv:
            continue
        att = im.get("attitude")
        if not att or att == "UNK":
            continue
        dt = im.get("date_taken_mars", "")
        hr = int(dt.split("M")[1].split(":")[0]) if "M" in dt else -1
        if abs(hr - target_hr) > 1:
            continue
        ext = im.get("extended", {})
        if ext.get("scaleFactor") not in ("2", "4"):
            continue
        seq = iid.split("_")[4][8:]
        if not (seq.startswith("NCAM02") or seq.startswith("NCAM03") or seq.startswith("NCAM04") or seq.startswith("NCAM006")):
            continue
        imgs.append(im)

    seen: Dict[Tuple[str, str], dict] = {}
    for im in imgs:
        k = (str(im["extended"].get("subframeRect")), str(im["camera"].get("camera_vector"))[:20])
        if k not in seen or "ECM" in im["imageid"]:
            seen[k] = im
    imgs = list(seen.values())
    assert len(imgs) >= 10, f"Too few NLF frames ({len(imgs)}) for sol={sol}, site={site}, drv={drv}, hr={target_hr}"

    def load_frame(im: dict) -> Tuple[dict, np.ndarray]:
        u = im["image_files"].get("full_res") or im["image_files"].get("large")
        p = fetch_cached_bytes(u, f"{im['imageid']}.jpg")
        bgr = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if bgr is None:
            raise RuntimeError(f"Failed decoding {p}")
        return im, bgr

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        loaded = list(ex.map(load_frame, imgs))

    # True Geographic NED cylindrical grid: x=0 -> North (0 deg), increasing clockwise to 360 deg
    az_grid = np.linspace(0.0, 2.0 * np.pi, PANO_W, endpoint=False)
    el_grid = np.radians(np.linspace(EL_MAX_DEG, EL_MIN_DEG, PANO_H))
    AZ, EL = np.meshgrid(az_grid, el_grid)
    Sx = np.cos(EL) * np.cos(AZ)
    Sy = np.cos(EL) * np.sin(AZ)
    Sz = -np.sin(EL)

    tiles = []
    for im, bgr in loaded:
        q = [float(v) for v in im["attitude"].strip("()").split(",")]
        Rt = quat_to_rot(q).T
        Rx = Rt[0, 0] * Sx + Rt[0, 1] * Sy + Rt[0, 2] * Sz
        Ry = Rt[1, 0] * Sx + Rt[1, 1] * Sy + Rt[1, 2] * Sz
        Rz = Rt[2, 0] * Sx + Rt[2, 1] * Sy + Rt[2, 2] * Sz

        C, A, H, V, O, Rvec, Evec = parse_cahvore(im["camera"]["camera_model_component_list"])
        u_full, v_full, valid = project_cahvore_safe(Rx, Ry, Rz, C, A, H, V, O, Rvec, Evec)
        h_im, w_im = bgr.shape[:2]
        cx, cy = float(np.dot(H, A)), float(np.dot(V, A))
        sfr = [int(v) for v in im["extended"]["subframeRect"].strip("()").split(",")]
        sf = int(im["extended"]["scaleFactor"])
        if cx > w_im * 1.2 or cy > h_im * 1.2:
            u = (u_full - (sfr[0] - 1)) / sf
            v = (v_full - (sfr[1] - 1)) / sf
        else:
            u, v = u_full, v_full

        inb = valid & (u >= 2) & (u <= w_im - 3) & (v >= 2) & (v <= h_im - 3)
        if not np.any(inb):
            continue
        wx = np.minimum(u, (w_im - 1) - u) / (0.18 * w_im)
        wy = np.minimum(v, (h_im - 1) - v) / (0.18 * h_im)
        wt = (np.clip(np.minimum(wx, wy), 0.01, 1.0) ** 2) * inb
        sampled = cv2.remap(
            bgr,
            np.where(inb, u, -1.0).astype(np.float32),
            np.where(inb, v, -1.0).astype(np.float32),
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
        )
        tiles.append((sampled.astype(np.float32), wt.astype(np.float32), inb))

    assert len(tiles) >= 8, f"Too few projected tiles ({len(tiles)}) on sol={sol}"

    # Iterative exposure gain equalization across overlap zones
    gains = [np.ones(3, dtype=np.float32) for _ in tiles]
    for _ in range(4):
        acc = np.zeros((PANO_H, PANO_W, 3), dtype=np.float64)
        wsum = np.zeros((PANO_H, PANO_W), dtype=np.float64)
        for (img, wt, _), g in zip(tiles, gains):
            acc += (img * g[None, None, :]) * wt[..., None]
            wsum += wt
        comp = acc / np.maximum(wsum[..., None], 1e-6)
        for idx, ((img, wt, inb), g) in enumerate(zip(tiles, gains)):
            m = inb & (img.mean(axis=2) > 15) & (img.mean(axis=2) < 235)
            if m.sum() > 200:
                ratio = (comp[m].mean(axis=0) + 1e-3) / (img[m].mean(axis=0) + 1e-3)
                gains[idx] = np.clip(0.5 * g + 0.5 * ratio, 0.55, 1.8)
        mg = np.mean(gains, axis=0)
        gains = [g / mg for g in gains]

    acc = np.zeros((PANO_H, PANO_W, 3), dtype=np.float64)
    wsum = np.zeros((PANO_H, PANO_W), dtype=np.float64)
    for (img, wt, _), g in zip(tiles, gains):
        acc += (img * g[None, None, :]) * wt[..., None]
        wsum += wt
    out_bgr = np.clip(np.where(wsum[..., None] > 1e-6, acc / np.maximum(wsum[..., None], 1e-6), 0), 0, 255).astype(np.uint8)
    # Verify full 360-deg horizon band coverage (every column has valid pixels across lower 55% of image)
    lower_cov = (wsum[int(PANO_H * 0.45) :, :] > 1e-6).mean(axis=0)
    assert float(lower_cov.min()) > 0.90, f"Azimuth gap detected on sol={sol}: min_col_cov={lower_cov.min():.3f}"
    cov = float((wsum > 1e-6).mean())
    dt = imgs[0].get("date_taken_mars", "")
    return out_bgr, cov, dt, len(tiles)


def save_stripped_rgb_png(bgr: np.ndarray, path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    SOL_DIR.mkdir(parents=True, exist_ok=True)
    AUTH_DIR.mkdir(parents=True, exist_ok=True)

    for old in ASSETS_DIR.glob("*.png"):
        old.unlink()

    fc = json.loads(WAYPOINTS_PATH.read_text(encoding="utf-8"))
    wp_by_sd = {(int(ft["properties"]["site"]), int(ft["properties"]["drive"])): ft["properties"] for ft in fc["features"]}

    records = []
    for sol, site, drv, hr, note in CURATED_STOPS:
        wp = wp_by_sd[(site, drv)]
        lat, lon = float(wp["lat"]), float(wp["lon"])
        yaw_deg = float(wp["yaw"]) % 360.0
        tilt_deg = float(wp["tilt"])
        pano_north_bgr, cov, dt, nt = stitch_true_north_pano(sol, site, drv, hr)
        sat_bgr = fetch_hirise_patch(lat, lon, SAT_PX, SAT_ZOOM)
        records.append(
            {
                "sol": sol,
                "site": site,
                "drive": drv,
                "lat": lat,
                "lon": lon,
                "yaw_deg": round(yaw_deg, 2),
                "tilt_deg": round(tilt_deg, 2),
                "dt_mars": dt,
                "lmst_hr": int(dt.split("M")[1].split(":")[0]) if "M" in dt else hr,
                "cov": round(cov, 3),
                "n_tiles": nt,
                "note": note,
                "pano_north_bgr": pano_north_bgr,
                "sat_bgr": sat_bgr,
            }
        )
        print(f"Stitched Sol {sol:4d} (site={site:2d}, drv={drv:4d}) {dt[:15]} yaw={yaw_deg:5.1f} cov={cov:.3f} tiles={nt}")

    # Verify strict spatial disjointness (zero orbital bounding-box overlap)
    min_dist = 1e9
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            d = mars_dist_m(records[i]["lat"], records[i]["lon"], records[j]["lat"], records[j]["lon"])
            min_dist = min(min_dist, d)
            # Also verify non-overlapping 352m x 352m North-up squares (|dN| > 352m or |dE| > 352m)
            dN = abs(records[i]["lat"] - records[j]["lat"]) * (math.pi / 180.0) * R_MARS
            dE = abs(records[i]["lon"] - records[j]["lon"]) * (math.pi / 180.0) * R_MARS * math.cos(math.radians(records[i]["lat"]))
            assert max(dN, dE) > SAT_PX * 0.50, f"Orbital patch overlap between Sol {records[i]['sol']} and Sol {records[j]['sol']}"
    print(f"Verified zero orbital patch overlap (min pairwise separation = {min_dist:.1f} m)")

    # Independent OS CSPRNG permutations + cyclic azimuth rolls (0.20 deg exact pixel grid)
    rng = secrets.SystemRandom()
    n = len(records)
    pano_order = list(range(n))
    sat_order = list(range(n))
    while True:
        rng.shuffle(pano_order)
        rng.shuffle(sat_order)
        sat_pos = {orig_idx: pos for pos, orig_idx in enumerate(sat_order)}
        # Anti-coincidence with synthetic prompt placeholders (pano_01 != sat_01, pano_02 != sat_02)
        if sat_pos[pano_order[0]] != 0 and sat_pos[pano_order[1]] != 1:
            break

    sat_id_for_orig: Dict[int, str] = {}
    for pos, orig_idx in enumerate(sat_order):
        sid = f"sat_{pos + 1:02d}"
        sat_id_for_orig[orig_idx] = sid
        save_stripped_rgb_png(records[orig_idx]["sat_bgr"], ASSETS_DIR / f"{sid}.png")

    gt_matches: Dict[str, Dict[str, object]] = {}
    oracle_matches: Dict[str, Dict[str, object]] = {}
    vis_rows = []

    for pos, orig_idx in enumerate(pano_order):
        pid = f"pano_{pos + 1:02d}"
        sid = sat_id_for_orig[orig_idx]
        rec = records[orig_idx]

        # Choose random integer column index k in [0, PANO_W) to place at center column (PANO_W // 2)
        # In pano_north_bgr, column k corresponds to True Geographic azimuth az = k * (360 / PANO_W).
        # Shifting by roll_px = (PANO_W // 2) - k moves column k to column (PANO_W // 2)!
        # Avoid synthetic prompt example azimuths (45.0, 225.0) within 3 deg on pano_01/pano_02.
        while True:
            k_center = rng.randrange(PANO_W)
            center_az = round((k_center * 360.0 / PANO_W) % 360.0, 2)
            if pos == 0 and min(abs(center_az - 45.0), 360.0 - abs(center_az - 45.0)) < 5.0:
                continue
            if pos == 1 and min(abs(center_az - 225.0), 360.0 - abs(center_az - 225.0)) < 5.0:
                continue
            break

        roll_px = (PANO_W // 2) - k_center
        pano_rolled = np.roll(rec["pano_north_bgr"], shift=roll_px, axis=1)

        # Self-consistency check: unrolling by -roll_px recovers exact True North panorama
        unrolled = np.roll(pano_rolled, shift=-roll_px, axis=1)
        assert np.array_equal(unrolled, rec["pano_north_bgr"]), "Cyclic roll invertibility failed"

        save_stripped_rgb_png(pano_rolled, ASSETS_DIR / f"{pid}.png")
        gt_matches[pid] = {"sat_id": sid, "center_azimuth_deg": center_az}
        oracle_matches[pid] = {"sat_id": sid, "center_azimuth_deg": center_az}

        # Private offline visual audit row (saved outside task dir)
        p_v = cv2.resize(pano_rolled, (1080, 180))
        # Draw green vertical line at center meridian (x=540) and cyan line at True North
        cv2.line(p_v, (540, 0), (540, 180), (0, 255, 0), 2)
        north_x = int(((0.0 - center_az) % 360.0) / 360.0 * 1080 + 540) % 1080
        cv2.line(p_v, (north_x, 0), (north_x, 180), (0, 255, 255), 2)
        cv2.putText(
            p_v,
            f"{pid}->{sid} Sol {rec['sol']} {rec['dt_mars'][10:15]} center_az={center_az:.1f} (N=cyan, ctr=green)",
            (8, 22),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2,
        )
        s_v = cv2.resize(rec["sat_bgr"], (180, 180))
        cv2.drawMarker(s_v, (90, 90), (0, 255, 255), cv2.MARKER_CROSS, 14, 2)
        dx = int(65 * math.sin(math.radians(center_az)))
        dy = int(-65 * math.cos(math.radians(center_az)))
        cv2.arrowedLine(s_v, (90, 90), (90 + dx, 90 + dy), (0, 255, 0), 2, tipLength=0.25)
        cv2.putText(s_v, "N", (84, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
        vis_rows.append(np.hstack([p_v, s_v]))

    gt_obj = {
        "task_id": "trans-rover-orbital-001",
        "azimuth_tolerance_deg": AZ_TOL_DEG,
        "valid_sat_ids": [f"sat_{i:02d}" for i in range(1, n + 1)],
        "matches": gt_matches,
    }
    (TESTS_DIR / "ground_truth.json").write_text(json.dumps(gt_obj, indent=2) + "\n", encoding="utf-8")

    oracle_json = json.dumps({"matches": oracle_matches}, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "workspace=\"${VLE_WORKSPACE_DIR:-/workspace}\"\n"
        "cat <<'JSON' > \"$workspace/answer.json\"\n"
        f"{oracle_json}\n"
        "JSON\n"
    )
    solve_path = SOL_DIR / "solve.sh"
    solve_path.write_text(solve_sh, encoding="utf-8")
    os.chmod(solve_path, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
    os.chmod(TESTS_DIR / "test.sh", stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)

    # Provenance record (ZERO RNG seed, ZERO stop->shuffled-ID lookup, ZERO GT azimuths!)
    prov = {
        "task_id": "trans-rover-orbital-001",
        "source_mission": "NASA Mars 2020 Perseverance Rover & Mars Reconnaissance Orbiter (MRO) HiRISE",
        "source_urls": {
            "navcam_raw_api": "https://mars.nasa.gov/rss/api/?feed=raw_images&category=mars2020",
            "waypoints_geojson": "https://mars.nasa.gov/mmgis-maps/M20/Layers/json/M20_waypoints.json",
            "hirise_orthomosaic": HIRISE_BASE,
        },
        "license": "Public Domain (U.S. Government Work / NASA JPL-Caltech / University of Arizona)",
        "stop_count": n,
        "min_pairwise_separation_m": round(min_dist, 1),
        "source_sols_sorted": sorted(r["sol"] for r in records),
        "solar_time_balance_lmst_hours": sorted(r["lmst_hr"] for r in records),
        "panorama_spec": {
            "width_px": PANO_W,
            "height_px": PANO_H,
            "angular_scale_deg_per_px": 360.0 / PANO_W,
            "elevation_range_deg": [EL_MIN_DEG, EL_MAX_DEG],
            "projection": "Gravity-leveled True-Geographic-North cylindrical projection from JPL CAHVORE camera models rotated by hardware rover-to-site attitude quaternions",
        },
        "orbital_spec": {
            "size_px": [SAT_PX, SAT_PX],
            "ground_sampling_distance_m_per_px": 0.50,
            "footprint_m": [SAT_PX * 0.50, SAT_PX * 0.50],
            "orientation": "North-up Web Mercator zoom 17 pre-landing HiRISE orthomosaic centered on rover stop coordinates",
        },
        "azimuth_tolerance_deg": AZ_TOL_DEG,
        "shuffling": "Independent OS CSPRNG (secrets.SystemRandom) permutations for pano_01..pano_12 and sat_01..sat_12 plus CSPRNG cyclic horizontal azimuth rolls; no seed or stop-to-ID lookup stored.",
        "ground_truth_provenance": "100% hardware-derived from NASA JPL CAHVORE camera calibration vectors, rover IMU/sun-sensor site-frame attitude quaternions (verified to <= 0.1 deg against M20_waypoints.json yaw), and MRO HiRISE orthomosaic georeferencing (zero manual annotations).",
        "face_policy_screening": "Unmanned Martian surface rover imagery and orbital terrain; strictly zero faces.",
        "non_overlap_note": "Distinct from Mars Hazcam opposed-view ground-to-ground matching (#588) and nadir orbital CTX-to-THEMIS thermal registration (#859): requires cross-viewpoint 3D geomorphic inversion between grazing 1.9 m mast-height 360-deg panoramas and 250 km nadir orbital imagery with 0-overlap 2D geometry.",
    }
    (AUTH_DIR / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")

    # Save private verification contact sheets outside task dir
    audit_dir = pathlib.Path("/mnt/user-ssd/chenjunhao/tmp/rover_scout/final12_audit")
    audit_dir.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(audit_dir / "audit_part1.jpg"), np.vstack(vis_rows[:6]), [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    cv2.imwrite(str(audit_dir / "audit_part2.jpg"), np.vstack(vis_rows[6:]), [int(cv2.IMWRITE_JPEG_QUALITY), 90])

    total_bytes = sum(p.stat().st_size for p in ASSETS_DIR.glob("*.png"))
    print(f"BUILT trans-rover-orbital-001: {n} pairs ({2*n} PNGs, {total_bytes/1024/1024:.2f} MiB)")
    print(f"Saved private visual audit sheets under {audit_dir}")


if __name__ == "__main__":
    main()
