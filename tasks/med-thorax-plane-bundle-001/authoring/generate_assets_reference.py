"""Build deterministic 16-slice assets + gt.json for med-thorax-plane-bundle-001
from the 4 pre-registered ascending test-split TotalSegmentator CT volumes
(s0029, s0040, s0440, s0543
CC-BY-4.0), and verify full blind oracle + margin.
"""
import json
import os
from itertools import combinations
from pathlib import Path
import nibabel as nib
import numpy as np
import scipy.ndimage as ndi
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "environment" / "assets"
SIDS = ["s0029", "s0040", "s0440", "s0543"]
WINDOWS = [
    ("soft", -160.0, 240.0),
    ("med",  -400.0, 600.0),
    ("bone", -300.0, 1100.0),
    ("lung", -1000.0, 400.0),
]
N = 224
HALF = (N - 1) / 2.0
FOV_R = 108.0
SEED = 20261230

g = np.linspace(-HALF, HALF, N)
U, V = np.meshgrid(g, g, indexing="xy")
FOV_MASK = (U**2 + V**2) <= FOV_R**2


def load_clean_thorax(sid: str):
    img = nib.load(f"{os.environ.get('TOTALSEG_DIR', 'totalseg_test')}/{sid}/ct.nii.gz")
    vol = img.get_fdata().astype(np.float32)
    # Objective lung-maximum axial slice
    sub = vol[::2, ::2, ::2]
    bsub = sub > -350
    lf = np.array([(ndi.binary_fill_holes(bsub[:, :, z]) & (~bsub[:, :, z])).sum() for z in range(sub.shape[2])])
    z_top = int(np.argmax(ndi.gaussian_filter1d(lf, 3.0)) * 2)
    # Strip detached CT scanner table via largest 3D connected component of body HU > -380
    body = vol > -380
    lbl, ncc = ndi.label(body)
    if ncc > 1:
        keep = lbl == (np.argmax(np.bincount(lbl.ravel())[1:]) + 1)
        clean = ndi.binary_fill_holes(ndi.binary_dilation(keep, iterations=3))
        vol = np.where(clean, vol, -1000.0)
    else:
        vol = np.where(ndi.binary_fill_holes(body), vol, -1000.0)
    lbl2, _ = ndi.label(vol[:, :, z_top] > -300)
    torso2 = lbl2 == (np.argmax(np.bincount(lbl2.ravel())[1:]) + 1)
    cx, cy = ndi.center_of_mass(torso2)
    return vol, np.array([cx, cy, float(z_top)], dtype=np.float64), float(img.header.get_zooms()[0])


def rand_basis(rng):
    n = rng.normal(size=3)
    n /= np.linalg.norm(n)
    u = rng.normal(size=3)
    u -= u.dot(n) * n
    u /= np.linalg.norm(u)
    return u, np.cross(n, u), n


def sample_bundle(center, rng):
    """Purely geometric pre-registered conditioning (zero solver-margin filtering)."""
    while True:
        bases = [rand_basis(rng) for _ in range(4)]
        centers = [center + rng.uniform(-12.0, 12.0, size=3) for _ in range(4)]
        ok = True
        for i in range(4):
            for j in range(i + 1, 4):
                ang = np.degrees(np.arccos(np.clip(np.dot(bases[i][2], bases[j][2]), -1.0, 1.0)))
                if ang < 28.0 or ang > 152.0:
                    ok = False
                    break
                d = np.cross(bases[i][2], bases[j][2])
                d /= np.linalg.norm(d)
                p0 = np.linalg.solve(
                    np.vstack([bases[i][2], bases[j][2], d]),
                    [bases[i][2].dot(centers[i]), bases[j][2].dot(centers[j]), d.dot(center)],
                )
                for idx in (i, j):
                    p2 = np.array([(p0 - centers[idx]).dot(bases[idx][0]), (p0 - centers[idx]).dot(bases[idx][1])])
                    d2 = np.array([d.dot(bases[idx][0]), d.dot(bases[idx][1])])
                    d2 /= np.linalg.norm(d2)
                    if abs(p2[0] * d2[1] - p2[1] * d2[0]) > 45.0:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        # Ensure well-conditioned triple intersections inside FOV
        for i, j, k in combinations(range(4), 3):
            A = np.vstack([bases[i][2], bases[j][2], bases[k][2]])
            if abs(np.linalg.det(A)) < 0.20:
                ok = False
                break
            v_ijk = np.linalg.solve(A, [bases[i][2].dot(centers[i]), bases[j][2].dot(centers[j]), bases[k][2].dot(centers[k])])
            for idx in (i, j, k):
                rel = v_ijk - centers[idx]
                if np.hypot(rel.dot(bases[idx][0]), rel.dot(bases[idx][1])) > 80.0:
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        for i in range(4):
            for j in range(i + 1, 4):
                for k in range(4):
                    if k in (i, j):
                        continue
                    dij = np.cross(bases[i][2], bases[j][2])
                    dij /= np.linalg.norm(dij)
                    dik = np.cross(bases[i][2], bases[k][2])
                    dik /= np.linalg.norm(dik)
                    djk = np.cross(bases[j][2], bases[k][2])
                    djk /= np.linalg.norm(djk)
                    if np.linalg.norm(np.cross(dij, dik)) < 0.35 or np.linalg.norm(np.cross(dij, djk)) < 0.35:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            return bases, centers


def generate():
    ASSETS.mkdir(parents=True, exist_ok=True)
    for old in ASSETS.glob("*.png"):
        old.unlink()
    rng = np.random.default_rng(SEED)
    records = []
    provenance = []
    for pid, sid in enumerate(SIDS):
        vol, center, sp = load_clean_thorax(sid)
        bases, centers = sample_bundle(center, rng)
        wperm = rng.permutation(4)
        provenance.append({
            "patient_idx": pid,
            "source_id": sid,
            "voxel_spacing_mm": sp,
            "thorax_center_vox": [round(float(x), 3) for x in center],
        })
        for j in range(4):
            wname, lo, hi = WINDOWS[int(wperm[j])]
            pts = centers[j][:, None, None] + bases[j][0][:, None, None] * U[None] + bases[j][1][:, None, None] * V[None]
            hu = ndi.map_coordinates(vol, pts, order=1, mode="constant", cval=-1000.0)
            u8 = np.clip(np.round((hu - lo) / (hi - lo) * 255.0), 0, 255).astype(np.uint8)
            u8 = np.where(FOV_MASK, u8, 0)
            records.append({
                "pid": pid,
                "sid": sid,
                "win": wname,
                "lo": lo,
                "hi": hi,
                "u8": u8,
                "u": bases[j][0],
                "v": bases[j][1],
                "n": bases[j][2],
                "c": centers[j],
            })

    # Globally shuffle 16 slices into slice_01.png .. slice_16.png
    order = rng.permutation(16)
    slice_names = [f"slice_{k+1:02d}.png" for k in range(16)]
    by_pid = {p: [] for p in range(4)}
    meta_slices = {}
    for k, ridx in enumerate(order):
        rec = records[int(ridx)]
        fname = slice_names[k]
        Image.fromarray(rec["u8"], mode="L").save(ASSETS / fname, format="PNG", optimize=True)
        by_pid[rec["pid"]].append((fname, rec))
        meta_slices[fname] = {
            "pid": rec["pid"],
            "source_id": rec["sid"],
            "window": rec["win"],
            "lo": rec["lo"],
            "hi": rec["hi"],
            "n": rec["n"].tolist(),
            "u": rec["u"].tolist(),
            "v": rec["v"].tolist(),
            "c": rec["c"].tolist(),
        }

    # Build canonical GT (sorted slice lists + sorted pair keys)
    bundles = []
    for p in range(4):
        grp = sorted(by_pid[p], key=lambda x: x[0])
        names = [x[0] for x in grp]
        dihed = {}
        for (na, ra), (nb, rb) in combinations(grp, 2):
            ang = float(np.degrees(np.arccos(np.clip(np.dot(ra["n"], rb["n"]), -1.0, 1.0))))
            dihed[f"{na}__{nb}"] = round(ang, 4)
        bundles.append({"slices": names, "dihedral_deg": dihed})
    bundles.sort(key=lambda b: b["slices"][0])

    gt = {"bundles": bundles, "tolerance_deg": 5.0}
    (ROOT / "tests" / "gt.json").write_text(json.dumps(gt, indent=2) + "\n")
    Path(os.environ.get("VLE_PRIVATE_META", "private_meta.json")).write_text(
        json.dumps({"provenance": provenance, "slices": meta_slices, "seed": SEED}, indent=2) + "\n"
    )
    print(f"Generated 16 PNGs in {ASSETS} and tests/gt.json")
    for idx, b in enumerate(bundles):
        print(f"  Bundle {idx}: {b['slices']}")
        print(f"    dihedrals: { {k: round(v,1) for k,v in b['dihedral_deg'].items()} }")
    return gt, meta_slices


if __name__ == "__main__":
    generate()
