#!/usr/bin/env python3
"""Build the VLE curve-stream counting task from the CC0 Indian Pines cube.

Each selected pure-core pixel's 200-band spectrum is rendered as a 2D grayscale
curve (x = band index, y = per-band normalized brightness), and the resulting
frames are played as a fast silent lossless video sweeping across pixels.

The task asks for the number of distinct land-cover classes present and the
exact pixel count of each class. Ground truth is derived deterministically
from the public cube and ground truth; every 100%-pure 3x3 core pixel is
eligible (uniform deterministic sampling, no classifier-error screening).

The reference detector performs piecewise-linear continuum removal at fixed
physical anchor wavelengths, z-scores the continuum-removed spectrum using
public unsupervised statistics, and matches it to continuum-removed pure-core
exemplars from non-selected pixels (<= 200/class).
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path

import numpy as np

CONTINUUM_ANCHORS_NM = [400, 500, 560, 680, 760, 860, 1070, 1300, 1600, 1850, 2050, 2100, 2300, 2489]

CLASS_DESCRIPTIONS = {
    "C1": {
        "name": "Corn",
        "spectral_basis": "Moderate red chlorophyll absorption near 660-680 nm, a moderate near-infrared plateau around 720-760 nm, and elevated shortwave-infrared reflectance around 2000-2200 nm with a shallow 970 nm water depression.",
        "diagnostic_absorption_nm": [[660, 680], [970, 1000], [2000, 2200]],
    },
    "C2": {
        "name": "Grass-trees",
        "spectral_basis": "Strong red chlorophyll absorption near 660-680 nm followed by a steep red-edge rise to a pronounced near-infrared plateau; moderate 970 nm water absorption and declining shortwave-infrared reflectance.",
        "diagnostic_absorption_nm": [[660, 680], [970, 1000], [2000, 2200]],
    },
    "C3": {
        "name": "Hay-windrowed",
        "spectral_basis": "Moderate red absorption with a weak red-edge step, a local reflectance maximum near 970 nm, and a broadly flat shortwave-infrared continuum; dry cut vegetation with little green chlorophyll.",
        "diagnostic_absorption_nm": [[660, 680], [970, 1000], [2000, 2200]],
    },
    "C4": {
        "name": "Soybean-min till",
        "spectral_basis": "Shallow red chlorophyll absorption near 660-680 nm, a low-contrast red edge, and a high nearly flat shortwave-infrared continuum with a noticeable 970 nm depression; broadleaf canopy over tilled soil.",
        "diagnostic_absorption_nm": [[660, 680], [970, 1000], [2000, 2200]],
    },
    "C5": {
        "name": "Wheat",
        "spectral_basis": "Strong red absorption, a gentle red-edge transition to a modest near-infrared plateau, and a steadily decreasing shortwave-infrared continuum; dense small-grain canopy.",
        "diagnostic_absorption_nm": [[660, 680], [970, 1000], [2000, 2200]],
    },
    "C6": {
        "name": "Woods",
        "spectral_basis": "Very strong red absorption with a steep red edge to a bright near-infrared plateau, followed by a marked decline into the shortwave infrared with a pronounced 970 nm water band; forest canopy with structural shadowing.",
        "diagnostic_absorption_nm": [[660, 680], [970, 1000], [2000, 2200]],
    },
}

PLOT_H = 128
LINE_HALF = 1


def load_mapping(authoring_dir):
    data = json.loads((authoring_dir / "curve_mapping.json").read_text(encoding="utf-8"))
    return {int(v["original_id"]): cid for cid, v in data["candidate_classes"].items()}


def normalize_bands(cube, pct=98.0, out_hi=223):
    h, w, n = cube.shape
    out = np.empty((h, w, n), dtype=np.uint8)
    for i in range(n):
        band = cube[:, :, i].astype(np.float64)
        p = np.percentile(band, pct)
        if p <= 0 or not np.isfinite(p):
            raise RuntimeError(f"degenerate band {i}: p{pct}={p}")
        out[:, :, i] = np.clip(np.rint(band / p * out_hi), 0, 255).astype(np.uint8)
    return out


def quantize_curve(spec_u8):
    """Exact reconstruction grid of a rendered curve frame."""
    return np.rint(np.rint(np.asarray(spec_u8, dtype=np.float64) / 255.0 * (PLOT_H - 1)) / (PLOT_H - 1) * 255.0)


def anchor_indices(wavelengths):
    return [int(np.argmin(np.abs(wavelengths - nm))) for nm in CONTINUUM_ANCHORS_NM]


def continuum_removed(spec, ai):
    vals = np.array([spec[max(0, i - 2):i + 3].max() for i in ai], dtype=np.float64)
    out = np.ones_like(spec, dtype=np.float64)
    for j in range(len(ai) - 1):
        lo, hi = ai[j], ai[j + 1]
        xs = np.arange(lo, hi + 1)
        cont = vals[j] + (vals[j + 1] - vals[j]) * (xs - lo) / (hi - lo)
        out[lo:hi + 1] = spec[lo:hi + 1] / np.maximum(cont, 1e-6)
    return out


def render_curve(spec_u8):
    frame = np.zeros((PLOT_H, len(spec_u8)), dtype=np.uint8)
    ys = np.rint(np.asarray(spec_u8, dtype=np.float64) / 255.0 * (PLOT_H - 1)).astype(int)
    for x, y in enumerate(ys):
        frame[max(0, y - LINE_HALF):min(PLOT_H, y + LINE_HALF + 1), x] = 255
    return frame


def encode_lossless_mkv(frames_hw, out_path, fps):
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-threads", "1", "-fflags", "+bitexact",
        "-f", "rawvideo", "-pix_fmt", "gray",
        "-s", f"{frames_hw.shape[2]}x{frames_hw.shape[1]}",
        "-r", f"{fps:.4f}", "-i", "-",
        "-an", "-map_metadata", "-1", "-c:v", "ffv1", "-level", "3",
        "-pix_fmt", "gray", str(out_path),
    ]
    proc = subprocess.run(cmd, input=frames_hw.tobytes(), capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg encode failed: {proc.stderr.decode('utf-8', 'ignore')}")


def decode_lossless_mkv(path, h, w):
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.uint8).reshape(-1, h, w)


def pure_core_pixels(y, cid):
    h, w = y.shape
    pure = np.zeros((h, w), dtype=bool)
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            pure[r, c] = (y[r - 1:r + 2, c - 1:c + 2] == cid).all()
    return np.argwhere(pure)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cube", required=True)
    ap.add_argument("--wavelengths", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--counts", required=True, help="comma-separated cid:n, e.g. C1:24,C2:36")
    ap.add_argument("--fps", type=float, default=10.0)
    ap.add_argument("--seed", type=int, default=20261231)
    ap.add_argument("--max-exemplars", type=int, default=200)
    ap.add_argument("--out-root", required=True)
    args = ap.parse_args()

    out_root = Path(args.out_root).resolve()
    authoring, assets = out_root / "authoring", out_root / "environment" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    cube = np.load(args.cube).astype(np.float32)
    label = np.load(args.label).astype(np.int32)
    if cube.ndim != 3 or label.shape != cube.shape[:2]:
        raise RuntimeError("cube/label shape mismatch")
    with Path(args.wavelengths).open(newline="", encoding="utf-8") as fh:
        rows = sorted(csv.DictReader(fh), key=lambda r: int(r["band_index"]))
    wavelengths = np.array([float(r["wavelength_nm"]) for r in rows], dtype=float)
    if len(wavelengths) != cube.shape[-1]:
        raise RuntimeError("wavelength count != cube band count")

    counts = {}
    for item in args.counts.split(","):
        cid, n = item.split(":")
        counts[cid.strip()] = int(n)
    sorted_cids = sorted(counts)

    frames_u8 = normalize_bands(cube)
    del cube
    ai = anchor_indices(wavelengths)
    orig_to_class = load_mapping(authoring)

    # Collect ALL 100%-pure 3x3 core pixels and their quantized spectra (public, unsupervised).
    pool = {}
    cr_list = []
    for cid in CLASS_DESCRIPTIONS:
        oid = [k for k, v in orig_to_class.items() if v == cid][0]
        pts = pure_core_pixels(label, oid)
        items = []
        for r, c in pts:
            avg = np.rint(frames_u8[r - 1:r + 2, c - 1:c + 2].mean(axis=(0, 1))).astype(np.uint8)
            q = quantize_curve(avg)
            cr_list.append(continuum_removed(q, ai))
            items.append((int(r), int(c), avg, q))
        pool[cid] = items
    cr_all = np.stack(cr_list).astype(np.float64)
    cr_mu = cr_all.mean(0)
    cr_sd = cr_all.std(0) + 1e-6

    # Uniform deterministic sampling over ALL pure-core pixels, no typicality/error screening.
    selected = []
    selected_keys = set()
    for cid in sorted_cids:
        items = pool[cid]
        take = rng.choice(len(items), counts[cid], replace=False)
        for i in take:
            r, c, avg, q = items[int(i)]
            selected.append((cid, r, c, avg))
            selected_keys.add((cid, r, c))
        if counts[cid] > len(items):
            raise RuntimeError(f"class {cid}: requested more curves than pure-core pixels")

    # Deterministic frame order: shuffle class blocks, row-major within class.
    blocks = {cid: [] for cid in sorted_cids}
    for cid, r, c, avg in selected:
        blocks[cid].append((r, c, avg))
    block_order = list(sorted_cids)
    rng.shuffle(block_order)
    frames, frame_cids = [], []
    for cid in block_order:
        for r, c, avg in sorted(blocks[cid], key=lambda t: (t[0], t[1])):
            frames.append(render_curve(avg))
            frame_cids.append(cid)
    frames = np.stack(frames)
    assert frames.shape == (len(selected), PLOT_H, len(wavelengths))

    (assets / "wavelengths.csv").write_text(
        "band_index,wavelength_nm\n" +
        "".join(f"{i},{v:.2f}\n" for i, v in enumerate(wavelengths)),
        encoding="utf-8",
    )
    (assets / "candidate_classes.json").write_text(
        json.dumps({
            "classes": [{"class_id": cid, **CLASS_DESCRIPTIONS[cid]}
                        for cid in sorted(CLASS_DESCRIPTIONS)],
            "continuum_anchors_nm": CONTINUUM_ANCHORS_NM,
        }, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    encode_lossless_mkv(frames, assets / "scan.mkv", args.fps)
    decoded = decode_lossless_mkv(assets / "scan.mkv", PLOT_H, len(wavelengths))
    if decoded.shape != frames.shape:
        raise RuntimeError("decoded frame count/shape mismatch")
    max_diff = int(np.abs(decoded.astype(np.int16) - frames.astype(np.int16)).max())
    if max_diff != 0:
        raise RuntimeError(f"lossless fidelity check failed: max pixel diff {max_diff} != 0 LSB")

    gt = {"task": "geo-hyperspectral-curve-count-001",
          "candidate_classes": sorted(CLASS_DESCRIPTIONS),
          "num_classes": len(sorted_cids),
          "counts": {cid: counts[cid] for cid in sorted_cids},
          "total_frames": len(selected)}
    (out_root / "tests" / "gt.json").write_text(
        json.dumps(gt, indent=2) + "\n", encoding="utf-8"
    )

    # CR-z exemplar bank strictly from non-selected pure-core pixels
    exemplars = {}
    for cid in CLASS_DESCRIPTIONS:
        cands = [q for r, c, avg, q in pool[cid] if (cid, r, c) not in selected_keys]
        rng.shuffle(cands)
        cands = cands[:args.max_exemplars]
        if len(cands) < 30:
            raise RuntimeError(f"class {cid}: only {len(cands)} non-selected exemplars")
        exemplars[cid] = [[round(float(v), 5) for v in (continuum_removed(q, ai) - cr_mu) / cr_sd]
                          for q in cands]

    oracle_params = {
        "plot_height": PLOT_H, "line_half": LINE_HALF,
        "band_count": len(wavelengths),
        "continuum_anchor_nm": CONTINUUM_ANCHORS_NM,
        "cr_mean": [round(float(v), 6) for v in cr_mu],
        "cr_std": [round(float(v), 6) for v in cr_sd],
        "exemplars": exemplars,
    }
    (out_root / "solution" / "oracle_params.json").write_text(
        json.dumps(oracle_params, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    # Oracle self-check on the encoded video
    pred_counts = {}
    for t in range(decoded.shape[0]):
        frame = decoded[t]
        ys = []
        for x in range(frame.shape[1]):
            col = np.where(frame[:, x] >= 128)[0]
            ys.append(float(np.median(col)) if len(col) else 0.0)
        spec = np.array(ys) / (PLOT_H - 1) * 255.0
        crz = (continuum_removed(spec, ai) - cr_mu) / cr_sd
        d = {cid: float(np.min(np.sum((np.asarray(bank) - crz[None, :]) ** 2, axis=1)))
             for cid, bank in exemplars.items()}
        cid = min(d, key=d.get)
        pred_counts[cid] = pred_counts.get(cid, 0) + 1
    ok = pred_counts == gt["counts"]

    # Authoring-side anti-template audit (TASK_DESIGN 2.1 #5): generic KMeans
    # cluster-size multisets in raw-z and CR-z vs the exact GT count multiset.
    attack_audit = {}
    try:
        from sklearn.cluster import KMeans
        specs = []
        for frame in decoded:
            ys = []
            for x in range(frame.shape[1]):
                col = np.where(frame[:, x] >= 128)[0]
                ys.append(float(np.median(col)) if len(col) else 0.0)
            specs.append(np.array(ys) / (PLOT_H - 1) * 255.0)
        sp = np.stack(specs)
        zmu, zsd = sp.mean(0), sp.std(0) + 1e-6
        feats = {
            "raw_z": (sp - zmu) / zsd,
            "cr_z": np.stack([(continuum_removed(s, ai) - cr_mu) / cr_sd for s in sp]),
        }
        true_sizes = sorted(gt["counts"].values(), reverse=True)
        for name, X in feats.items():
            for k in (gt["num_classes"], gt["num_classes"] + 1):
                km = KMeans(k, n_init=20, random_state=0).fit_predict(X)
                sizes = sorted(np.bincount(km).tolist(), reverse=True)
                attack_audit[f"{name}_kmeans{k}"] = {
                    "cluster_sizes": sizes,
                    "matches_gt_multiset": bool(sizes == true_sizes),
                }
    except ImportError:
        attack_audit = {"skipped": "scikit-learn unavailable in authoring environment"}

    report = {
        "source": "Indian Pine Test Site 3, AVIRIS 200-band corrected cube, Purdue PURR doi:10.4231/R7RX991C (CC0 1.0)",
        "seed": args.seed, "fps": args.fps, "plot_height": PLOT_H,
        "total_frames": len(selected), "num_classes": len(sorted_cids),
        "frame_resolution": f"{len(wavelengths)}x{PLOT_H}",
        "duration_sec": round(len(selected) / args.fps, 3),
        "curve_selection": "uniform deterministic sampling over ALL 100%-label-pure 3x3 core pixels (no typicality ranking, no classifier-error screening)",
        "detector": "piecewise-linear continuum removal at 14 fixed anchor wavelengths, public unsupervised CR z-scoring, nearest neighbor to non-selected CR pure-core exemplars (<=200/class)",
        "max_codec_pixel_diff": max_diff,
        "predicted_counts": pred_counts, "reference_counts": gt["counts"],
        "oracle_all_pass": ok,
        "anti_template_audit": attack_audit,
    }
    (authoring / "保真与标定报告.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for p in (assets / "wavelengths.csv", assets / "candidate_classes.json",
              out_root / "tests" / "gt.json", out_root / "solution" / "oracle_params.json",
              authoring / "保真与标定报告.json"):
        b = p.read_bytes()
        if b"\r\n" in b:
            p.write_bytes(b.replace(b"\r\n", b"\n"))
    assets_mb = sum(p.stat().st_size for p in assets.iterdir() if p.is_file()) / (1024 * 1024)
    print(json.dumps({"report": report, "assets_mib": round(assets_mb, 2)}, indent=2))
    if not ok or max_diff != 0:
        raise SystemExit("Oracle self-check or lossless fidelity failed")


if __name__ == "__main__":
    main()
