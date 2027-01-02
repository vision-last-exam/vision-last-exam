#!/usr/bin/env python3
"""Reproducible asset and ground-truth generator for bio-mouse-stpt-nissl-001.

Inputs (Allen Mouse Brain CCFv3 25 um isotropic NRRD volumes):
  - average_template_25.nrrd:
    https://download.alleninstitute.org/informatics-archive/current-release/mouse_ccf/average_template/average_template_25.nrrd
  - ara_nissl_25.nrrd:
    https://download.alleninstitute.org/informatics-archive/current-release/mouse_ccf/ara_nissl/ara_nissl_25.nrrd

Modes:
  1. Exact reproduction from committed geometry manifests (default):
     python3 authoring/generate_task.py --atlas-dir /path/to/allen_ccf --task-dir . --out-dir /tmp/repro
  2. Fresh seeded sampling of off-center pivots, rotations, scales, and 3D oblique tilts:
     python3 authoring/generate_task.py --atlas-dir /path/to/allen_ccf --out-dir /tmp/fresh --seed 20270111
"""

import argparse
import gzip
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

PARENT_SIZE = 384
QUERY_SIZE = 128
REF_AP_SLICES = (286, 444)
DEFAULT_NOISE_SEED = 20270111

CURATED_STATIONS = [
  {
    "ap": 118,
    "hemi": "L",
    "cx": 196,
    "cy": 164,
    "r": 80
  },
  {
    "ap": 158,
    "hemi": "L",
    "cx": 196,
    "cy": 188,
    "r": 96
  },
  {
    "ap": 178,
    "hemi": "R",
    "cx": 280,
    "cy": 188,
    "r": 96
  },
  {
    "ap": 196,
    "hemi": "L",
    "cx": 166,
    "cy": 140,
    "r": 96
  },
  {
    "ap": 252,
    "hemi": "R",
    "cx": 256,
    "cy": 128,
    "r": 96
  },
  {
    "ap": 268,
    "hemi": "L",
    "cx": 196,
    "cy": 128,
    "r": 96
  },
  {
    "ap": 286,
    "hemi": "R",
    "cx": 256,
    "cy": 122,
    "r": 96
  },
  {
    "ap": 304,
    "hemi": "L",
    "cx": 148,
    "cy": 140,
    "r": 96
  },
  {
    "ap": 322,
    "hemi": "R",
    "cx": 310,
    "cy": 152,
    "r": 96
  },
  {
    "ap": 340,
    "hemi": "L",
    "cx": 136,
    "cy": 140,
    "r": 96
  },
  {
    "ap": 358,
    "hemi": "R",
    "cx": 274,
    "cy": 128,
    "r": 96
  },
  {
    "ap": 376,
    "hemi": "L",
    "cx": 160,
    "cy": 110,
    "r": 96
  },
  {
    "ap": 424,
    "hemi": "R",
    "cx": 280,
    "cy": 158,
    "r": 96
  },
  {
    "ap": 444,
    "hemi": "L",
    "cx": 172,
    "cy": 140,
    "r": 96
  },
  {
    "ap": 462,
    "hemi": "R",
    "cx": 292,
    "cy": 134,
    "r": 96
  }
]


def read_nrrd(path: Path) -> np.ndarray:
    with open(path, "rb") as f:
        header = {}
        while True:
            line = f.readline()
            if line in (b"\n", b"\r\n", b""):
                break
            s = line.decode("utf-8", errors="ignore").strip()
            if ":" in s and not s.startswith("#"):
                k, v = s.split(":", 1)
                header[k.strip()] = v.strip()
        raw = f.read()
    if header.get("encoding") == "gzip":
        raw = gzip.decompress(raw)
    dt = np.dtype({"uint16": np.uint16, "unsigned short": np.uint16, "float": np.float32, "float32": np.float32}[header["type"]])
    dt = dt.newbyteorder(">" if header.get("endian") == "big" else "<")
    sizes = [int(x) for x in header["sizes"].split()]
    return np.frombuffer(raw, dtype=dt).reshape(sizes, order="F")


def circ_mask(sz: int) -> np.ndarray:
    yy, xx = np.ogrid[:sz, :sz]
    c = (sz - 1) / 2.0
    return ((xx - c) ** 2 + (yy - c) ** 2) <= (c - 0.5) ** 2


def norm_u8(arr: np.ndarray, p_lo: float = 1.0, p_hi: float = 99.5) -> np.ndarray:
    nz = arr[arr > 0]
    if nz.size == 0:
        return np.zeros_like(arr, dtype=np.uint8)
    lo, hi = np.percentile(nz, [p_lo, p_hi])
    out = np.clip((arr.astype(np.float32) - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    out[arr == 0] = 0.0
    return (out * 255.0).astype(np.uint8)


def render_stpt_parent(stpt_vol: np.ndarray, st: dict, m_parent: np.ndarray) -> np.ndarray:
    ap, r, cx_v, cy_v = st["ap"], st["r"], st["cx"], st["cy"]
    s_crop = stpt_vol[ap, cy_v - r:cy_v + r, cx_v - r:cx_v + r]
    stpt_p = cv2.resize(norm_u8(s_crop), (PARENT_SIZE, PARENT_SIZE), interpolation=cv2.INTER_CUBIC)
    stpt_p[~m_parent] = 0
    return stpt_p


def render_oblique_nissl_query(
    nissl_smooth: np.ndarray,
    st: dict,
    center_x: float,
    center_y: float,
    rotation_deg: float,
    scale_p: float,
    tilt_deg: float,
    tilt_phi: float,
    m128: np.ndarray,
    rng_np: np.random.Generator,
) -> np.ndarray:
    ap, r, cx_v, cy_v = st["ap"], st["r"], st["cx"], st["cy"]
    vox_per_px = (2.0 * r) / float(PARENT_SIZE)
    x0_v = (cx_v - r) + (center_x + 0.5) * vox_per_px - 0.5
    y0_v = (cy_v - r) + (center_y + 0.5) * vox_per_px - 0.5

    gy, gx = np.mgrid[0:QUERY_SIZE, 0:QUERY_SIZE].astype(np.float64)
    u = gx - 63.5
    v = gy - 63.5
    rad_r = math.radians(rotation_deg)
    dx_p = (math.cos(rad_r) * u - math.sin(rad_r) * v) / scale_p
    dy_p = (math.sin(rad_r) * u + math.cos(rad_r) * v) / scale_p
    dx_v = dx_p * vox_per_px
    dy_v = dy_p * vox_per_px
    dz_v = math.tan(math.radians(tilt_deg)) * (
        math.cos(math.radians(tilt_phi)) * dx_v + math.sin(math.radians(tilt_phi)) * dy_v
    )

    coords = np.array([ap + dz_v, y0_v + dy_v, x0_v + dx_v])
    q_raw = map_coordinates(nissl_smooth, coords, order=3, mode="constant", cval=0.0).astype(np.float32)
    q_raw = cv2.GaussianBlur(q_raw, (0, 0), 0.7)
    lo, hi = np.percentile(q_raw[m128], [1.0, 99.5])
    q_n = np.clip((q_raw - lo) / max(hi - lo, 1e-6), 0.0, 1.0) * 255.0
    q_n = np.clip(q_n + rng_np.normal(0.0, 3.0, (QUERY_SIZE, QUERY_SIZE)), 0.0, 255.0)
    qu = q_n.astype(np.uint8)
    qu[~m128] = 0
    return qu


def pick_angle(rng: np.random.Generator) -> float:
    while True:
        ang = round(float(rng.uniform(0.0, 360.0)), 2)
        if min(abs(((ang - k + 180.0) % 360.0) - 180.0) for k in (0.0, 90.0, 180.0, 270.0)) >= 14.0:
            return ang


def reproduce_from_manifests(atlas_dir: Path, task_dir: Path, out_dir: Path, noise_seed: int) -> None:
    stpt_vol = read_nrrd(atlas_dir / "average_template_25.nrrd")
    nissl_vol = read_nrrd(atlas_dir / "ara_nissl_25.nrrd")
    nissl_smooth = gaussian_filter(nissl_vol.astype(np.float32), sigma=0.75)

    gt = json.loads((task_dir / "tests" / "gt.json").read_text(encoding="utf-8"))
    ref_ann = json.loads(
        (task_dir / "environment" / "assets" / "references" / "reference_annotations.json").read_text(encoding="utf-8")
    )["references"]
    prov = json.loads((task_dir / "authoring" / "provenance_and_baselines.json").read_text(encoding="utf-8"))
    tilt_by_ap = {s["ap"]: (s["tilt_deg"], s["tilt_phi"]) for s in prov["sites"]}
    st_by_ap = {s["ap"]: s for s in CURATED_STATIONS}

    m_p = circ_mask(PARENT_SIZE)
    m_128 = circ_mask(QUERY_SIZE)
    rng_np = np.random.default_rng(noise_seed)

    for sub in ("environment/assets/references", "environment/assets/stpt", "environment/assets/nissl", "tests"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    for (qfn, info), ap in zip(sorted(ref_ann.items()), REF_AP_SLICES):
        st = st_by_ap[ap]
        tilt_deg, tilt_phi = tilt_by_ap[ap]
        par = render_stpt_parent(stpt_vol, st, m_p)
        qry = render_oblique_nissl_query(
            nissl_smooth, st, info["center_x"], info["center_y"], info["rotation_deg"], info["scale"],
            tilt_deg, tilt_phi, m_128, rng_np,
        )
        Image.fromarray(par).save(out_dir / "environment/assets/references" / info["parent"])
        Image.fromarray(qry).save(out_dir / "environment/assets/references" / qfn)

    (out_dir / "environment/assets/references/reference_annotations.json").write_text(
        json.dumps({"references": ref_ann}, indent=2) + "\n", encoding="utf-8"
    )

    for qfn, entry in sorted(gt["matches"].items()):
        ap = entry["ap_slice_25um"]
        st = st_by_ap[ap]
        par = render_stpt_parent(stpt_vol, st, m_p)
        qry = render_oblique_nissl_query(
            nissl_smooth, st, entry["center_x"], entry["center_y"], entry["rotation_deg"], entry["scale"],
            entry["oblique_tilt_deg"], entry["oblique_tilt_azimuth_deg"], m_128, rng_np,
        )
        Image.fromarray(par).save(out_dir / "environment/assets/stpt" / entry["parent"])
        Image.fromarray(qry).save(out_dir / "environment/assets/nissl" / qfn)

    (out_dir / "tests/gt.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")


def generate_fresh(atlas_dir: Path, out_dir: Path, seed: int) -> None:
    stpt_vol = read_nrrd(atlas_dir / "average_template_25.nrrd")
    nissl_vol = read_nrrd(atlas_dir / "ara_nissl_25.nrrd")
    nissl_smooth = gaussian_filter(nissl_vol.astype(np.float32), sigma=0.75)

    m_p = circ_mask(PARENT_SIZE)
    m_128 = circ_mask(QUERY_SIZE)
    rng = np.random.default_rng(seed)

    for sub in ("environment/assets/references", "environment/assets/stpt", "environment/assets/nissl", "tests"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    sites = []
    for st in CURATED_STATIONS:
        ap, r, cx_v, cy_v = st["ap"], st["r"], st["cx"], st["cy"]
        stpt_p = render_stpt_parent(stpt_vol, st, m_p)
        n_crop = nissl_vol[ap, cy_v - r:cy_v + r, cx_v - r:cx_v + r]
        nissl_p = cv2.resize(norm_u8(n_crop), (PARENT_SIZE, PARENT_SIZE), interpolation=cv2.INTER_CUBIC)
        gn = cv2.Sobel(nissl_p, cv2.CV_32F, 1, 0, ksize=3) ** 2 + cv2.Sobel(nissl_p, cv2.CV_32F, 0, 1, ksize=3) ** 2

        dfrac = round(float(rng.uniform(0.35, 0.44)), 4)
        sub_diam = dfrac * PARENT_SIZE
        sub_r = sub_diam / 2.0
        scale_p = round(128.0 / sub_diam, 5)
        c_p = (PARENT_SIZE - 1) / 2.0
        max_off = c_p - sub_r - 12.0
        min_fill = 0.96 if ap < 370 else 0.85

        cands = []
        yy, xx = np.ogrid[:PARENT_SIZE, :PARENT_SIZE]
        for _ in range(220):
            rad = float(rng.uniform(26.0, max_off))
            th = float(rng.uniform(0.0, 2.0 * math.pi))
            tx = round(c_p + rad * math.cos(th), 2)
            ty = round(c_p + rad * math.sin(th), 2)
            cm = ((xx - tx) ** 2 + (yy - ty) ** 2) <= (sub_r - 4.0) ** 2
            if cm.sum() < 200:
                continue
            if (stpt_p[cm] > 3).mean() < min_fill or (nissl_p[cm] > 3).mean() < min_fill:
                continue
            cands.append((float(gn[cm].mean()) * float(nissl_p[cm].std()), tx, ty))
        cands.sort(reverse=True)
        _, cx, cy = cands[int(rng.integers(0, min(12, len(cands))))]
        rot = pick_angle(rng)
        tilt_deg = round(float(rng.uniform(11.0, 16.0)), 2)
        tilt_phi = round(float(rng.uniform(0.0, 360.0)), 2)
        qu = render_oblique_nissl_query(nissl_smooth, st, cx, cy, rot, scale_p, tilt_deg, tilt_phi, m_128, rng)
        sites.append({
            "ap": ap, "stpt": stpt_p, "query": qu,
            "center_x": cx, "center_y": cy, "rotation_deg": rot, "scale": scale_p,
            "diam_frac": dfrac, "tilt_deg": tilt_deg, "tilt_phi": tilt_phi,
        })

    refs = [s for s in sites if s["ap"] in REF_AP_SLICES]
    blinds = [s for s in sites if s["ap"] not in REF_AP_SLICES]
    po = rng.permutation(len(blinds)).tolist()
    qo = rng.permutation(len(blinds)).tolist()
    par_of = {si: f"stpt_{pi + 1:02d}.png" for pi, si in enumerate(po)}

    ref_ann = {}
    for ri, s in enumerate(refs, 1):
        pfn, qfn = f"ref_{ri:02d}_parent.png", f"ref_{ri:02d}_query.png"
        Image.fromarray(s["stpt"]).save(out_dir / "environment/assets/references" / pfn)
        Image.fromarray(s["query"]).save(out_dir / "environment/assets/references" / qfn)
        ref_ann[qfn] = {
            "parent": pfn, "center_x": s["center_x"], "center_y": s["center_y"],
            "rotation_deg": s["rotation_deg"], "scale": s["scale"],
            "sub_roi_diameter_px": round(s["diam_frac"] * PARENT_SIZE, 2),
        }
    (out_dir / "environment/assets/references/reference_annotations.json").write_text(
        json.dumps({"references": ref_ann}, indent=2) + "\n", encoding="utf-8"
    )

    for pi, si in enumerate(po, 1):
        Image.fromarray(blinds[si]["stpt"]).save(out_dir / "environment/assets/stpt" / f"stpt_{pi:02d}.png")

    gt_matches = {}
    for qi, si in enumerate(qo, 1):
        qfn = f"nissl_{qi:02d}.png"
        s = blinds[si]
        Image.fromarray(s["query"]).save(out_dir / "environment/assets/nissl" / qfn)
        gt_matches[qfn] = {
            "parent": par_of[si], "center_x": s["center_x"], "center_y": s["center_y"],
            "rotation_deg": s["rotation_deg"], "scale": s["scale"], "ap_slice_25um": s["ap"],
            "oblique_tilt_deg": s["tilt_deg"], "oblique_tilt_azimuth_deg": s["tilt_phi"],
        }
    (out_dir / "tests/gt.json").write_text(
        json.dumps({"task": "bio-mouse-stpt-nissl-001", "thresholds": {"max_pos_err_px": 18.0, "max_rot_err_deg": 12.0}, "matches": gt_matches}, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate bio-mouse-stpt-nissl-001 assets and gt.json from Allen CCFv3 NRRD volumes.")
    parser.add_argument("--atlas-dir", type=Path, required=True, help="Directory containing average_template_25.nrrd and ara_nissl_25.nrrd")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for regenerated assets and gt.json")
    parser.add_argument("--task-dir", type=Path, default=None, help="Existing task directory for exact manifest reproduction")
    parser.add_argument("--seed", type=int, default=DEFAULT_NOISE_SEED, help="RNG seed for Gaussian noise or fresh sampling")
    args = parser.parse_args()
    if args.task_dir is not None:
        reproduce_from_manifests(args.atlas_dir, args.task_dir, args.out_dir, args.seed)
    else:
        generate_fresh(args.atlas_dir, args.out_dir, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
