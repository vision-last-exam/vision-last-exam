#!/usr/bin/env python3
"""Build the VLE task package from the CC0 Indian Pines AVIRIS cube and GT.

Inputs (prepared locally under _local_raw/, never committed to Git):
  --cube         float32 .npy (H, W, N) wavelength-ascending, 200 bands
  --wavelengths  CSV with header 'band_index,wavelength_nm' (N rows)
  --label        int .npy (H, W) with Indian Pines original class ids 1..16

Outputs (written into the task directory):
  environment/assets/scan.mkv, wavelengths.csv, blind_units.json, landcover_classes.json
  tests/gt.json
  solution/oracle_params.json
  authoring/保真与标定报告.json

Blind units are drawn uniformly and deterministically from ALL 100%-label-pure
3x3 core windows (Manhattan separation >= 10 px).  No classifier-based typicality
ranking or error-based sample screening is used.  The reference detector performs
piecewise-linear continuum removal at fixed physical anchor wavelengths, z-scores
the continuum-removed spectrum using public unsupervised statistics, and matches
it to continuum-removed pure-core exemplars from non-blind pixels (<= 200/class).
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


def load_mapping(authoring_dir):
    data = json.loads((authoring_dir / "地物映射.json").read_text(encoding="utf-8"))
    return {int(v["original_id"]): cid for cid, v in data["classes"].items()}


def normalize_bands(cube, pct=98.0, out_hi=223):
    """Per-band scalar gain matching band p98 to a common level."""
    h, w, n = cube.shape
    out = np.empty((h, w, n), dtype=np.uint8)
    for i in range(n):
        band = cube[:, :, i].astype(np.float64)
        p = np.percentile(band, pct)
        if p <= 0 or not np.isfinite(p):
            raise RuntimeError(f"degenerate band {i}: p{pct}={p}")
        out[:, :, i] = np.clip(np.rint(band / p * out_hi), 0, 255).astype(np.uint8)
    return out


def anchor_indices(wavelengths):
    return [int(np.argmin(np.abs(wavelengths - nm))) for nm in CONTINUUM_ANCHORS_NM]


def continuum_removed(spec, ai):
    """Piecewise-linear continuum removal; returns R(lambda)/continuum(lambda)."""
    vals = np.array([spec[max(0, i - 2):i + 3].max() for i in ai], dtype=np.float64)
    out = np.ones_like(spec, dtype=np.float64)
    for j in range(len(ai) - 1):
        lo, hi = ai[j], ai[j + 1]
        xs = np.arange(lo, hi + 1)
        cont = vals[j] + (vals[j + 1] - vals[j]) * (xs - lo) / (hi - lo)
        out[lo:hi + 1] = spec[lo:hi + 1] / np.maximum(cont, 1e-6)
    return out


def encode_lossless_mkv(frames_u8, out_path, fps):
    h, w, n = frames_u8.shape
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-threads", "1", "-fflags", "+bitexact",
        "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}",
        "-r", f"{fps:.4f}", "-i", "-",
        "-an", "-map_metadata", "-1", "-c:v", "ffv1", "-level", "3",
        "-pix_fmt", "gray", str(out_path),
    ]
    frame_stream = np.transpose(frames_u8, (2, 0, 1)).tobytes()
    proc = subprocess.run(cmd, input=frame_stream, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg encode failed: {proc.stderr.decode('utf-8', 'ignore')}")


def decode_lossless_mkv(path, h, w):
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    )
    frames = np.frombuffer(proc.stdout, dtype=np.uint8).reshape(-1, h, w)
    return np.transpose(frames, (1, 2, 0))


def pure_box_candidates(mapped, cid, box):
    h, w = mapped.shape
    target = (mapped == cid).astype(np.int32)
    integral = np.pad(target, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    sums = integral[box:, box:] - integral[:-box, box:] - integral[box:, :-box] + integral[:-box, :-box]
    ys, xs = np.where(sums == box * box)
    return [(int(x), int(y)) for y, x in zip(ys.tolist(), xs.tolist())]


def pick_boxes(mapped, class_ids, per_class, box, rng, min_sep=10):
    """Uniform deterministic sampling over ALL 100% pure-core windows; no typicality ranking."""
    chosen, occupied = [], []
    for cid in sorted(class_ids):
        cands = pure_box_candidates(mapped, cid, box)
        rng.shuffle(cands)
        picked = 0
        for x, y in cands:
            if any(abs(x - ox) + abs(y - oy) < min_sep for ox, oy in occupied):
                continue
            chosen.append((cid, x, y, box, box))
            occupied.append((x, y))
            picked += 1
            if picked >= per_class:
                break
        if picked < per_class:
            raise RuntimeError(f"class {cid}: only {picked}/{per_class} separated pure-core boxes")
    rng.shuffle(chosen)
    return chosen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cube", required=True, help="float32 .npy (H,W,N), wavelength ascending")
    ap.add_argument("--wavelengths", required=True, help="CSV: band_index,wavelength_nm")
    ap.add_argument("--label", required=True, help="int .npy (H,W) with original ids 1..16")
    ap.add_argument("--crop", required=True, help="x0,y0,x1,y1")
    ap.add_argument("--per-class", type=int, default=2)
    ap.add_argument("--box", type=int, default=3)
    ap.add_argument("--fps", type=float, default=9.0)
    ap.add_argument("--seed", type=int, default=20261231)
    ap.add_argument("--max-exemplars", type=int, default=200)
    ap.add_argument("--out-root", required=True)
    args = ap.parse_args()

    out_root = Path(args.out_root).resolve()
    authoring = out_root / "authoring"
    assets = out_root / "environment" / "assets"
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

    x0, y0, x1, y1 = (int(v) for v in args.crop.split(","))
    cube = cube[y0:y1, x0:x1, :]
    label = label[y0:y1, x0:x1]
    orig_to_class = load_mapping(authoring)
    mapped = np.full(label.shape, "", dtype=object)
    for oid, cid in orig_to_class.items():
        mapped[label == oid] = cid

    frames_u8 = normalize_bands(cube)
    del cube
    ai = anchor_indices(wavelengths)
    class_ids = sorted(CLASS_DESCRIPTIONS)

    # strict 100% label-pure 3x3 core pool per class
    pure_pixels = {}
    cr_list = []
    for cid in class_ids:
        pts = np.array(pure_box_candidates(mapped, cid, args.box), dtype=np.int32)
        if len(pts) < 50:
            raise RuntimeError(f"class {cid}: only {len(pts)} pure boxes")
        pure_pixels[cid] = pts
        for x, y in pts:
            spec = frames_u8[y:y + args.box, x:x + args.box].mean(axis=(0, 1))
            cr_list.append(continuum_removed(spec, ai))
    cr_all = np.stack(cr_list).astype(np.float64)
    cr_mu = cr_all.mean(0)
    cr_sd = cr_all.std(0) + 1e-6

    boxes = pick_boxes(mapped, class_ids, args.per_class, args.box, rng)
    blind_units = [{"unit_id": f"unit_{i + 1:02d}", "bbox": [x, y, bw, bh]}
                   for i, (_, x, y, bw, bh) in enumerate(boxes)]
    gt_units = {u["unit_id"]: cls for u, (cls, _, _, _, _) in zip(blind_units, boxes)}

    (assets / "wavelengths.csv").write_text(
        "frame_index,wavelength_nm\n" +
        "".join(f"{i},{v:.2f}\n" for i, v in enumerate(wavelengths)),
        encoding="utf-8",
    )
    (assets / "blind_units.json").write_text(json.dumps(blind_units, indent=2) + "\n", encoding="utf-8")
    (assets / "landcover_classes.json").write_text(
        json.dumps({
            "classes": [{"class_id": cid, **CLASS_DESCRIPTIONS[cid]} for cid in class_ids],
            "continuum_anchors_nm": CONTINUUM_ANCHORS_NM,
        }, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    encode_lossless_mkv(frames_u8, assets / "scan.mkv", args.fps)
    decoded = decode_lossless_mkv(assets / "scan.mkv", *frames_u8.shape[:2])
    if decoded.shape != frames_u8.shape:
        raise RuntimeError("decoded frame count/shape mismatch")
    max_diff = int(np.abs(decoded.astype(np.int16) - frames_u8.astype(np.int16)).max())
    if max_diff != 0:
        raise RuntimeError(f"lossless fidelity check failed: max pixel diff {max_diff} != 0 LSB")

    (out_root / "tests" / "gt.json").write_text(
        json.dumps({"task": "geo-hyperspectral-landcover-001", "classes": class_ids,
                    "units": gt_units}, indent=2) + "\n",
        encoding="utf-8",
    )

    # CR-z exemplar bank strictly from non-blind pure-core windows
    blind_xy = [(x, y) for _, x, y, _, _ in boxes]
    exemplars = {}
    for cid in class_ids:
        cands = [(int(x), int(y)) for x, y in pure_pixels[cid]
                 if all(abs(int(x) - bx) + abs(int(y) - by) >= args.box + 2 for bx, by in blind_xy)]
        rng.shuffle(cands)
        cands = cands[:args.max_exemplars]
        if len(cands) < 30:
            raise RuntimeError(f"class {cid}: only {len(cands)} non-blind exemplars")
        bank = []
        for x, y in cands:
            spec = decoded[y:y + args.box, x:x + args.box].mean(axis=(0, 1))
            crz = (continuum_removed(spec, ai) - cr_mu) / cr_sd
            bank.append([round(float(v), 5) for v in crz])
        exemplars[cid] = bank

    oracle_params = {
        "band_count": len(wavelengths),
        "continuum_anchor_nm": CONTINUUM_ANCHORS_NM,
        "cr_mean": [round(float(v), 6) for v in cr_mu],
        "cr_std": [round(float(v), 6) for v in cr_sd],
        "exemplars": exemplars,
    }
    (out_root / "solution" / "oracle_params.json").write_text(
        json.dumps(oracle_params, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    oracle_check = {}
    margins = []
    all_ok = True
    for u in blind_units:
        x, y, bw, bh = u["bbox"]
        spec = decoded[y:y + bh, x:x + bw].mean(axis=(0, 1))
        crz = (continuum_removed(spec, ai) - cr_mu) / cr_sd
        dists = {cid: min(float(np.sum((crz - np.asarray(vec)) ** 2)) for vec in bank)
                 for cid, bank in exemplars.items()}
        order = sorted(dists.items(), key=lambda kv: kv[1])
        pred = order[0][0]
        margin = order[1][1] - order[0][1]
        margins.append(margin)
        ref = gt_units[u["unit_id"]]
        ok = pred == ref
        all_ok &= ok
        oracle_check[u["unit_id"]] = {
            "prediction": pred, "reference": ref, "pass": ok,
            "margin": round(margin, 4), "runner_up": order[1][0],
        }

    # Authoring-side anti-template audit (TASK_DESIGN 2.1 #5): generic unsupervised
    # KMeans + exhaustive N! cluster-to-class permutation ceiling on the shipped
    # blind-unit spectra, in both raw z-score and CR-z feature spaces.
    attack_audit = {}
    try:
        import itertools
        from sklearn.cluster import KMeans

        flat_dec = decoded.reshape(-1, decoded.shape[-1]).astype(np.float64)
        zmu, zsd = flat_dec.mean(0), flat_dec.std(0) + 1e-6
        x_raw, x_cr, y_ref = [], [], []
        for u in blind_units:
            x, y, bw, bh = u["bbox"]
            spec = decoded[y:y + bh, x:x + bw].mean(axis=(0, 1))
            x_raw.append((spec - zmu) / zsd)
            x_cr.append((continuum_removed(spec, ai) - cr_mu) / cr_sd)
            y_ref.append(gt_units[u["unit_id"]])
        labels = sorted(set(y_ref))
        y_idx = np.array([labels.index(v) for v in y_ref])
        perms = list(itertools.permutations(range(len(labels))))
        for name, feat in (("raw_z", np.stack(x_raw)), ("cr_z", np.stack(x_cr))):
            km = KMeans(len(labels), n_init=20, random_state=0).fit_predict(feat)
            best = max(sum(perm[c] == y_idx[i] for i, c in enumerate(km)) for perm in perms)
            attack_audit[name] = {
                "kmeans_best_permutation": int(best),
                "unit_count": int(len(y_idx)),
                "full_score_blocked": bool(best < len(y_idx)),
            }
    except ImportError:
        attack_audit = {"skipped": "scikit-learn unavailable in authoring environment"}

    report = {
        "source": "Indian Pine Test Site 3, AVIRIS 200-band corrected cube, Purdue PURR doi:10.4231/R7RX991C (CC0 1.0)",
        "seed": args.seed,
        "crop": [x0, y0, x1, y1],
        "band_count": len(wavelengths),
        "wavelength_range_nm": [float(wavelengths.min()), float(wavelengths.max())],
        "resolution": f"{frames_u8.shape[1]}x{frames_u8.shape[0]}",
        "fps": args.fps,
        "duration_sec": round(len(wavelengths) / args.fps, 3),
        "box": args.box,
        "box_selection": "uniform deterministic sampling from ALL 100%-label-pure 3x3 core windows (no typicality ranking, no classifier-error screening), Manhattan separation >= 10 px",
        "detector": "piecewise-linear continuum removal at 14 fixed anchor wavelengths, public unsupervised CR z-scoring, nearest neighbor to non-blind CR pure-core exemplars (<=200/class)",
        "max_codec_pixel_diff": max_diff,
        "min_margin": round(min(margins), 4),
        "oracle_self_check": oracle_check,
        "oracle_all_pass": all_ok,
        "anti_template_audit": attack_audit,
    }
    (authoring / "保真与标定报告.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for p in (assets / "wavelengths.csv", assets / "blind_units.json",
              assets / "landcover_classes.json", out_root / "tests" / "gt.json",
              out_root / "solution" / "oracle_params.json",
              authoring / "保真与标定报告.json"):
        b = p.read_bytes()
        if b"\r\n" in b:
            p.write_bytes(b.replace(b"\r\n", b"\n"))
    assets_mb = sum(p.stat().st_size for p in assets.iterdir() if p.is_file()) / (1024 * 1024)
    print(json.dumps({
        "resolution": report["resolution"], "fps": args.fps,
        "duration_sec": report["duration_sec"], "assets_mib": round(assets_mb, 2),
        "max_codec_pixel_diff": max_diff, "min_margin": report["min_margin"],
        "oracle_all_pass": all_ok,
    }, indent=2))
    if not all_ok or min(margins) <= 0:
        raise SystemExit("Oracle self-check failed; do not tune on blind answers")


if __name__ == "__main__":
    main()
