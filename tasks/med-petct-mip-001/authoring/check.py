#!/usr/bin/env python3
"""Comprehensive anti-leakage, integrity, and classical-CV red-team audit for `med-petct-mip-001`."""
from __future__ import annotations

import json
import math
import pathlib
import struct
import sys
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr

TASK_DIR = pathlib.Path(__file__).resolve().parents[1]
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "ground_truth.json"
PROV_PATH = TASK_DIR / "authoring" / "provenance.json"


def check_png_chunks(path: pathlib.Path) -> List[str]:
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG signature: {path}"
    pos = 8
    bad: List[str] = []
    while pos < len(raw):
        length = struct.unpack_from(">I", raw, pos)[0]
        ctype = raw[pos + 4 : pos + 8].decode("ascii", "replace")
        if ctype not in ("IHDR", "PLTE", "IDAT", "IEND"):
            bad.append(ctype)
        pos += 12 + length
    return bad


def extract_ct_panels(sheet: np.ndarray) -> Dict[str, np.ndarray]:
    # Matches compose_ct_sheet geometry: GUTTER=8, PANEL_W=240, PANEL_H=332, HEADER_H=22
    g, w, h, hh = 8, 240, 332, 22
    coords = {
        "ant": (g, g + hh),
        "mid": (g + w + g, g + hh),
        "post": (g, g + h + hh + g + hh),
        "sag": (g + w + g, g + h + hh + g + hh),
    }
    return {k: sheet[y : y + h, x : x + w] for k, (x, y) in coords.items()}


def zncc(a: np.ndarray, b: np.ndarray) -> float:
    af = a.astype(np.float32) - float(a.mean())
    bf = b.astype(np.float32) - float(b.mean())
    return float((af * bf).sum() / (np.linalg.norm(af) * np.linalg.norm(bf) + 1e-8))


def score_matrix(S: np.ndarray, true_idx: List[int]) -> Tuple[int, int]:
    ri, ci = linear_sum_assignment(-S)
    hung = sum(1 for r, c in zip(ri, ci) if c == true_idx[r])
    top1 = sum(1 for i in range(len(true_idx)) if int(np.argmax(S[i])) == true_idx[i])
    return hung, top1


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    manifest = json.loads((ASSETS_DIR / "manifest.json").read_text(encoding="utf-8"))
    prov = json.loads(PROV_PATH.read_text(encoding="utf-8"))

    # 1. Provenance anti-seed-leakage & strict_zero_face check
    prov_txt = PROV_PATH.read_text(encoding="utf-8").lower()
    assert "seed" not in prov_txt, "Seed string leaked into provenance.json!"
    assert prov["license"] == "CC BY 4.0"
    assert prov["site"] == "Azienda Ospedaliero Universitaria Careggi"
    assert prov["scanner"] == "Philips GEMINI TF TOF 16"
    for it in prov["items"]:
        z_top_key = "z_top_ct_mm" if "z_top_ct_mm" in it else "z_top_mm"
        assert it[z_top_key] <= it["z_lung_top_mm"] - 3.9, f"Zero-face crop violated: {it}"
        assert it["source_license"] == "CC BY 4.0"

    # 2. Load images & audit PNG chunks + sizes
    pet_ids = [f"pet_{i:02d}" for i in range(1, 17)]
    ct_ids = [f"ct_{i:02d}" for i in range(1, 17)]
    pets: Dict[str, np.ndarray] = {}
    cts: Dict[str, np.ndarray] = {}
    ct_panels: Dict[str, Dict[str, np.ndarray]] = {}
    pet_sizes: List[int] = []
    ct_sizes_matched: List[int] = []
    true_idx: List[int] = []
    thetas: List[float] = []

    for pid in pet_ids:
        p = ASSETS_DIR / "pet" / f"{pid}.png"
        bad = check_png_chunks(p)
        assert not bad, f"Unexpected PNG chunks in {p}: {bad}"
        arr = np.asarray(Image.open(p))
        assert arr.shape == (332, 240) and arr.dtype == np.uint8, f"Bad PET shape: {arr.shape}"
        pets[pid] = arr
        pet_sizes.append(p.stat().st_size)

    for cid in ct_ids:
        p = ASSETS_DIR / "ct" / f"{cid}.png"
        bad = check_png_chunks(p)
        assert not bad, f"Unexpected PNG chunks in {p}: {bad}"
        arr = np.asarray(Image.open(p))
        assert arr.shape == (732, 504) and arr.dtype == np.uint8, f"Bad CT shape: {arr.shape}"
        cts[cid] = arr
        ct_panels[cid] = extract_ct_panels(arr)

    seen_ct = set()
    for pid in pet_ids:
        entry = gt["predictions"][pid]
        cid = entry["ct_id"]
        assert cid in ct_ids and cid not in seen_ct
        seen_ct.add(cid)
        true_idx.append(ct_ids.index(cid))
        thetas.append(float(entry["azimuth_deg"]))
        ct_sizes_matched.append((ASSETS_DIR / "ct" / f"{cid}.png").stat().st_size)

    assert len(seen_ct) == 16
    assert gt["predictions"]["pet_01"]["ct_id"] != "ct_01", "pet_01 collides with instruction example!"

    # 3. Statistical & metadata anti-leakage audits
    rho_sz, p_sz = spearmanr(pet_sizes, ct_sizes_matched)
    laps = [float(np.var(cv2.Laplacian(pets[pid].astype(np.float32), cv2.CV_32F))) for pid in pet_ids]
    diag = [abs(math.sin(2.0 * math.radians(t))) for t in thetas]
    rho_iso, p_iso = spearmanr(diag, laps)

    pet_spans, ct_spans = [], []
    for pid, tidx in zip(pet_ids, true_idx):
        ys = np.where((255 - pets[pid]).max(axis=1) > 40)[0]
        pet_spans.append(float(ys.max() - ys.min()) if len(ys) else 0.0)
        ca = ct_panels[ct_ids[tidx]]["ant"]
        lys = np.where(((ca < 35) & (np.arange(240)[None, :] > 45) & (np.arange(240)[None, :] < 195)).sum(axis=1) > 18)[0]
        ct_spans.append(float(lys.max() - lys.min()) if len(lys) else 0.0)
    rho_sp, p_sp = spearmanr(pet_spans, ct_spans)

    print(f"[Audit 1] PNG chunk metadata stripped (32/32)    : PASS")
    print(f"[Audit 2] File-size Spearman(PET, matched CT)    : rho={rho_sz:+.3f} (p={p_sz:.3f})")
    print(f"[Audit 3] theta mod 90 isotropy Spearman         : rho={rho_iso:+.3f} (p={p_iso:.3f})")
    print(f"[Audit 4] PET uptake span vs CT lung span        : rho={rho_sp:+.3f} (p={p_sp:.3f})")

    # 3b. Forensic Z-slice 2nd-derivative FFT & fixed-border audits (anti-scale/shift side-channel)
    freqs = np.fft.rfftfreq(16384, d=1.0)
    mask_pet = (freqs >= 0.30) & (freqs <= 0.50)
    mask_ct = (freqs >= 0.24) & (freqs <= 0.48)
    max_pet_fft_snr = 0.0
    for pid in pet_ids:
        arr = pets[pid].astype(np.float64)
        assert float(arr[0].mean()) == 255.0 and float(arr[-1].mean()) == 255.0, f"Fixed border fade missing on {pid}"
        d2 = np.abs(np.diff(arr, n=2, axis=0)).mean(axis=1)
        d2 -= d2.mean()
        spec = np.abs(np.fft.rfft(d2, n=16384))
        band = spec[mask_pet]
        snr = float(band.max() / (np.median(band) + 1e-9))
        max_pet_fft_snr = max(max_pet_fft_snr, snr)

    max_ct_fft_snr = 0.0
    for cid in ct_ids:
        specs = []
        for k in ("ant", "mid", "post", "sag"):
            arr = ct_panels[cid][k].astype(np.float64)
            d2 = np.abs(np.diff(arr, n=2, axis=0)).mean(axis=1)
            d2 -= d2.mean()
            specs.append(np.abs(np.fft.rfft(d2, n=16384)))
        spec = np.mean(specs, axis=0)
        band = spec[mask_ct]
        snr = float(band.max() / (np.median(band) + 1e-9))
        max_ct_fft_snr = max(max_ct_fft_snr, snr)

    print(f"[Audit 5] PET 4mm Z-slice FFT max SNR (<= 4.5x)  : {max_pet_fft_snr:.2f}x")
    print(f"[Audit 6] CT  5mm Z-slice FFT max SNR (<= 4.5x)  : {max_ct_fft_snr:.2f}x")
    assert max_pet_fft_snr <= 4.5, f"PET 4mm Z-slice FFT scale side-channel detected: {max_pet_fft_snr:.2f}x"
    assert max_ct_fft_snr <= 4.5, f"CT 5mm Z-slice FFT scale side-channel detected: {max_ct_fft_snr:.2f}x"

    # 4. Classical-CV red-team attacks
    N = 16
    S_zncc = np.zeros((N, N))
    S_zprof = np.zeros((N, N))
    S_grad = np.zeros((N, N))
    S_sift = np.zeros((N, N))
    S_soft = np.zeros((N, N))
    sift = cv2.SIFT_create(800)
    bf = cv2.BFMatcher()

    for i, pid in enumerate(pet_ids):
        p_inv = 255.0 - pets[pid].astype(np.float32)
        pz = p_inv.mean(axis=1)
        pg = np.hypot(cv2.Sobel(p_inv, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(p_inv, cv2.CV_32F, 0, 1, ksize=3))
        p_sm = cv2.resize(p_inv, (64, 96))
        _, d1 = sift.detectAndCompute(pets[pid], None)

        for j, cid in enumerate(ct_ids):
            pans = ct_panels[cid]
            S_zncc[i, j] = max(abs(zncc(p_inv, pans[k])) for k in ("ant", "mid", "post", "sag"))

            cz = sum(pans[k].astype(np.float32).mean(axis=1) for k in ("ant", "mid", "post", "sag")) / 4.0
            best_z = -1e9
            for sc in (0.92, 0.96, 1.0, 1.04, 1.08):
                ys = np.clip(np.linspace(0, 331, 332) * sc + (1 - sc) * 166.0, 0, 331)
                pzs = np.interp(ys, np.arange(332), pz)
                for sh in range(-24, 25, 4):
                    a1 = pzs[max(0, sh) : 332 + min(0, sh)]
                    b1 = cz[max(0, -sh) : 332 + min(0, -sh)]
                    best_z = max(best_z, zncc(a1, b1))
            S_zprof[i, j] = best_z

            best_g = -1e9
            for k in ("ant", "mid", "post", "sag"):
                cf = pans[k].astype(np.float32)
                cg = np.hypot(cv2.Sobel(cf, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(cf, cv2.CV_32F, 0, 1, ksize=3))
                best_g = max(best_g, float(cv2.matchTemplate(cg, pg[28:-28, 24:-24], cv2.TM_CCOEFF_NORMED).max()))
            S_grad[i, j] = best_g

            if d1 is not None and len(d1) >= 2:
                _, d2 = sift.detectAndCompute(cts[cid], None)
                if d2 is not None and len(d2) >= 2:
                    S_sift[i, j] = sum(1 for m, n_ in bf.knnMatch(d1, d2, k=2) if m.distance < 0.78 * n_.distance)

            st_c = sum(((pans[k] > 85) & (pans[k] < 190)).astype(np.float32) for k in ("ant", "mid", "post")) / 3.0
            st_s = ((pans["sag"] > 85) & (pans["sag"] < 190)).astype(np.float32)
            comb_c = cv2.resize(st_c, (64, 96))
            comb_s = cv2.resize(st_s, (64, 96))
            best_s = -1e9
            for cand in (comb_c, comb_c[:, ::-1], comb_s, comb_s[:, ::-1]):
                best_s = max(best_s, float(cv2.matchTemplate(cand, p_sm[8:-8, 8:-8], cv2.TM_CCOEFF_NORMED).max()))
            S_soft[i, j] = best_s

    attacks = [
        ("2D ZNCC max|corr| (4 CT panels)", S_zncc),
        ("1D Z-profile (scale+shift)", S_zprof),
        ("2D Gradient TM_CCOEFF_NORMED", S_grad),
        ("SIFT keypoint matches", S_sift),
        ("Soft-tissue CT template + flip", S_soft),
    ]
    for name, mat in attacks:
        h_ok, t_ok = score_matrix(mat, true_idx)
        print(f"[RedTeam] {name:34s}: hung={h_ok:2d}/16 top1={t_ok:2d}/16")
        assert h_ok <= 4 and t_ok <= 4, f"Classical CV shortcut exceeded threshold on {name}: hung={h_ok}, top1={t_ok}"

    print("ALL AUTHORING & RED-TEAM CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
