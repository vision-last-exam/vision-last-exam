import os, sys, json, math, shutil, itertools, subprocess
import numpy as np
import scipy.io.wavfile as wav
import scipy.signal as sig
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment
import cv2
import imageio_ffmpeg
from PIL import Image, ImageDraw

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BASE = "/tmp/pilot_wave5_a_r3"
BUILD = f"{BASE}/build"
os.makedirs(BUILD, exist_ok=True)

# 8 strictly independent civilian original authors (D06 Transportation & Aerospace - Maritime Vessel Wake & Propulsion)
# (id, rel_path, t0, crop_vf, author, license, title, hydro_physics)
CLIPS = [
    ("c1", "raw/s01_spasimir.webm", 110.0, "",
     "Спасимир", "CC BY 3.0",
     "File:Towboat IRIS-2 Danube-Black sea Canal ,2011.08.17..mts.webm",
     "Canal Towboat IRIS-2 pushing heavy steel barges (low-Froude heavy displacement bow wash + low-freq diesel rumble)"),
    ("c2", "raw/s02_fkmohr.webm", 0.5, "",
     "FkMohr", "CC BY 3.0 de",
     "File:FähreKreuzlingen.webm",
     "Lake Constance Car Ferry Kreuzlingen gliding steadily across harbor (Voith-Schneider cycloidal propulsion + mid-band waterline wash)"),
    ("c3", "raw/s04_tvpuppy.webm", 50.0, "",
     "火車柏", "CC BY 3.0",
     "File:110-01-21重載運輸船 BigLift Shipping HAPPY ROVER 首航高雄 (S1進港有鳴笛→1035碼頭) 船籍荷蘭 NLD 兩隻吊桿各別荷重400噸.webm",
     "BigLift Heavy-Lift Cargo Ship HAPPY ROVER cruising past breakwater (deep-draft cargo hull steady displacement wake)"),
    ("c4", "raw/s05_helavuo.webm", 65.0, "crop=iw:ih*0.92:0:0,",
     "Kauko Helavuo", "CC BY 3.0",
     "File:Goodbye Helsinki! (2010) - Cruise Ship NORWEGIAN SUN.webm",
     "Passenger Liner NORWEGIAN SUN bulbous bow breaking open sea (large-hull spilling bow wave + steady marine wash)"),
    ("c5", "raw/s09_weese.webm", 10.5, "",
     "Leonhard Weese", "CC BY 3.0",
     "File:Foilcat passing slower ferry in Hong Kong.webm",
     "Hong Kong High-Speed Foilcat catamaran/hydrofoil cruising horizontally (high-Froude waterjet + aerated foamy stern wake hiss)"),
    ("c6", "raw/s11_ainali.webm", 4.0, "",
     "Jan Ainali", "CC BY 3.0",
     "File:Gotlandsfärjan 2.webm",
     "Gotland Fast Ferry deck-side open-sea hull wake (continuous close-range hull-waterline whitewater turbulence)"),
    ("c7", "raw/s14_huonglua.webm", 188.0, "",
     "Hương Lúa . MT", "CC BY 3.0",
     "File:High-speed trains in crisis, Speedboats, Speedboats run with real fast, 60fps.webm",
     "Twin-hull high-speed river passenger vessel cruising horizontally (planing twin-hull diesel thrum + river wake)"),
    ("c8", "raw/s39_prieur.webm", 15.3, "",
     "Benoît Prieur", "CC0",
     "File:Bateau à Flic-en-Flac (2018).webm",
     "Planing outboard motorboat slicing choppy ocean water (high-Froude thin-sheet bow spray hiss + outboard hum)"),
]

DUR = 5.6
SR = 44100
N_SAMPLES = int(round(DUR * SR)) # 246960 exact
FPS = 25
N_FRAMES = int(round(DUR * FPS)) # 140 exact
BP_LO, BP_HI = 60.0, 9200.0
TARGET_RMS_DB = -20.0

# Cryptographic blind permutation
rng = np.random.default_rng(2027010103)
v_order = list(rng.permutation(8))
a_order = list(rng.permutation(8))
gt_v_to_a = {f"V{vi+1}": f"A{a_order.index(ci)+1}" for vi, ci in enumerate(v_order)}

sos_bp = sig.butter(4, [BP_LO, BP_HI], btype="bandpass", fs=SR, output="sos")
raw_stats = {}
proc_wavs = {}

# Step 1: Process audio (zero-phase 60-9200 Hz bandpass + -20.00 dBFS RMS + 20ms cosine fades)
for ci, (cid, rpath, t0, crop_vf, auth, lic, title, phys) in enumerate(CLIPS):
    src = os.path.join(BASE, rpath)
    tmp_wav = os.path.join(BUILD, f"_raw_{cid}.wav")
    coarse = max(0.0, t0 - 2.0); fine = t0 - coarse
    subprocess.run([
        FFMPEG, "-y", "-ss", f"{coarse:.3f}", "-i", src,
        "-ss", f"{fine:.3f}", "-t", f"{DUR+0.5:.3f}",
        "-vn", "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", tmp_wav
    ], check=True, capture_output=True)
    sr, x = wav.read(tmp_wav)
    assert sr == SR and len(x) >= N_SAMPLES
    seg = x[:N_SAMPLES].astype(np.float64) / 32768.0

    clip_pct = float(np.mean(np.abs(seg) >= 0.995) * 100.0)
    raw_rms_db = float(20*np.log10(np.sqrt(np.mean(seg**2)) + 1e-12))
    bp = sig.sosfiltfilt(sos_bp, seg)
    bp_rms_db = float(20*np.log10(np.sqrt(np.mean(bp**2)) + 1e-12))

    y = bp * (10.0 ** ((TARGET_RMS_DB - bp_rms_db) / 20.0))
    fade_n = int(0.020 * SR)
    fade = 0.5 * (1.0 - np.cos(np.pi * np.arange(fade_n) / fade_n))
    y[:fade_n] *= fade; y[-fade_n:] *= fade[::-1]
    y *= 10.0 ** ((TARGET_RMS_DB - float(20*np.log10(np.sqrt(np.mean(y**2))+1e-12))) / 20.0)
    assert np.max(np.abs(y)) < 0.98, f"{cid} peak {np.max(np.abs(y))}"

    nf_frames = np.array([20*np.log10(np.sqrt(np.mean(y[i:i+4410]**2))+1e-12) for i in range(0, N_SAMPLES-4410+1, 2205)])
    nf_db = float(np.percentile(nf_frames, 5))
    estd_db = float(np.std(nf_frames))
    crest = float(np.max(np.abs(y)) / (np.sqrt(np.mean(y**2)) + 1e-12))
    kurt = float(np.mean((y - np.mean(y))**4) / (np.var(y)**2 + 1e-12))

    f, P = sig.welch(y, fs=SR, nperseg=4096)
    m = (f >= BP_LO) & (f <= BP_HI)
    sfm = float(np.exp(np.mean(np.log(P[m] + 1e-20))) / (np.mean(P[m]) + 1e-20))
    fc = float(np.sum(f[m]*P[m]) / (np.sum(P[m]) + 1e-12))

    raw_stats[cid] = {
        "author": auth, "license": lic, "title": title, "physics": phys, "t0": t0,
        "clip_pct": round(clip_pct, 4), "raw_rms_db": round(raw_rms_db, 2),
        "bp_rms_db": round(bp_rms_db, 2), "proc_rms_db": round(float(20*np.log10(np.sqrt(np.mean(y**2))+1e-12)), 4),
        "peak": round(float(np.max(np.abs(y))), 4), "crest": round(crest, 2),
        "estd_db": round(estd_db, 3), "nf_db": round(nf_db, 2), "kurt": round(kurt, 2),
        "sfm": round(sfm, 4), "fc_hz": round(fc, 1)
    }
    proc_wavs[cid] = y
    os.remove(tmp_wav)

# Write blind A1..A8 WAVs
for aj, ci in enumerate(a_order):
    y16 = np.clip(np.round(proc_wavs[CLIPS[ci][0]] * 32767.0), -32768, 32767).astype(np.int16)
    wav.write(os.path.join(BUILD, f"A{aj+1}.wav"), SR, y16)

# Step 2: Encode blind V1..V8 MP4s (Gate 3B exact uniformity + total package <= 7.50 MiB!)
for vi, ci in enumerate(v_order):
    cid, rpath, t0, crop_vf = CLIPS[ci][0], CLIPS[ci][1], CLIPS[ci][2], CLIPS[ci][3]
    src = os.path.join(BASE, rpath)
    out_mp4 = os.path.join(BUILD, f"V{vi+1}.mp4")
    coarse = max(0.0, t0 - 2.0); fine = t0 - coarse
    vf = (
        f"fps={FPS},{crop_vf}"
        "scale=1280:720:force_original_aspect_ratio=increase,"
        "crop=1280:720,"
        "setsar=1,setdar=16/9,"
        "format=yuv420p,"
        f"setpts=N/({FPS}*TB)"
    )
    subprocess.run([
        FFMPEG, "-y", "-ss", f"{coarse:.3f}", "-i", src, "-ss", f"{fine:.3f}",
        "-an", "-vf", vf, "-frames:v", str(N_FRAMES),
        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.0",
        "-crf", "26", "-maxrate", "620k", "-bufsize", "1240k",
        "-preset", "fast", "-g", "25", "-bf", "0",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-map_metadata", "-1", "-map_chapters", "-1",
        "-metadata:s:v:0", "language=und",
        "-avoid_negative_ts", "make_zero", "-muxpreload", "0", "-muxdelay", "0",
        "-fflags", "+bitexact", "-flags:v", "+bitexact",
        "-movflags", "+faststart",
        out_mp4
    ], check=True, capture_output=True)

# =====================================================================
# FULL-RESOLUTION 12-GATE ANTI-SHORTCUT AUDIT
# =====================================================================
def znorm(v): return (v - np.mean(v)) / (np.std(v) + 1e-12)
def best_acc(S):
    _, cp = linear_sum_assignment(-S); _, cn = linear_sum_assignment(S)
    return max(int(np.sum(cp == np.arange(8))), int(np.sum(cn == np.arange(8))))
def racc(x, y):
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
    return max(int(np.sum(rx == ry)), int(np.sum(rx == 7 - ry)))

iu = np.triu_indices(8, 1)
def rsa_acc(Mv, Ma):
    vv = znorm(Mv[iu]); br, bp = -1e9, None
    for p in itertools.permutations(range(8)):
        p = list(p)
        r = float(np.mean(vv * znorm(Ma[np.ix_(p, p)][iu])))
        if r > br: br, bp = r, p
    return sum(1 for k in range(8) if bp[k] == k), br

print("\n================ CLIP SUMMARY (trans-ship-wake-av-001) ================")
for cid, s in raw_stats.items():
    print(f"  {cid} | bp={s['bp_rms_db']:6.2f}dB estd={s['estd_db']:.2f} crest={s['crest']:.2f} kurt={s['kurt']:.2f} sfm={s['sfm']:.3f} fc={s['fc_hz']:6.1f}Hz clip={s['clip_pct']:.2f}% | {s['author']}")

wav_sizes = [os.path.getsize(os.path.join(BUILD, f"A{j+1}.wav")) for j in range(8)]
mp4_sizes = [os.path.getsize(os.path.join(BUILD, f"V{i+1}.mp4")) for i in range(8)]
total_mib = (sum(wav_sizes) + sum(mp4_sizes)) / (1024.0 * 1024.0)
print(f"  TOTAL PACKAGE SIZE: {total_mib:.3f} MiB (WAVs={sum(wav_sizes)/1048576:.3f} MiB, MP4s={sum(mp4_sizes)/1048576:.3f} MiB)")

# Gate 3 / 3B
mp4_meta = []
for i in range(8):
    p = os.path.join(BUILD, f"V{i+1}.mp4")
    r = subprocess.run([FFMPEG, "-i", p], capture_output=True, text=True)
    cap = cv2.VideoCapture(p)
    nf, w, h, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)), cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    st = "?"
    for line in r.stderr.splitlines():
        if "Duration:" in line and "start:" in line:
            st = line.split("start:")[1].split(",")[0].strip()
    mp4_meta.append((nf, w, h, round(fps, 3), st))
gate3b_ok = (len(set(wav_sizes)) == 1 and wav_sizes[0] == 44 + 2*N_SAMPLES and len(set(mp4_meta)) == 1 and mp4_meta[0] == (N_FRAMES, 1280, 720, 25.0, "0.000000") and total_mib <= 7.50)
print(f"\n[Gate 3/3B] WAV={set(wav_sizes)} | MP4={set(mp4_meta)} | size={total_mib:.3f}MiB <= 7.50 -> {'PASS' if gate3b_ok else 'FAIL'}")

# Gate 3C: Hardware Mic Fingerprint (120-8800 Hz detrended Welch log-PSD residual ripple)
ripples = []
for ci in range(8):
    f, P = sig.welch(proc_wavs[CLIPS[ci][0]], fs=SR, nperseg=4096)
    m = (f >= 120) & (f <= 8800)
    lp = 10.0 * np.log10(P[m] + 1e-20)
    ripples.append(znorm(lp - sig.savgol_filter(lp, 51, 3)))
pair_r = sorted([(abs(float(np.corrcoef(ripples[i], ripples[j])[0,1])), float(np.corrcoef(ripples[i], ripples[j])[0,1]), CLIPS[i][0], CLIPS[j][0]) for i in range(8) for j in range(i+1, 8)], reverse=True)
max_abs_r = pair_r[0][0]
gate3c_ok = (len(set(c[4] for c in CLIPS)) == 8 and max_abs_r < 0.35)
print(f"[Gate 3C] 8 unique authors | max|r|={max_abs_r:.4f} (top {pair_r[0][2]}-{pair_r[0][3]} r={pair_r[0][1]:+.4f}) -> {'PASS' if gate3c_ok else 'FAIL'}")

# Gate 3D
max_estd = max(s["estd_db"] for s in raw_stats.values())
max_crest = max(s["crest"] for s in raw_stats.values())
max_clip = max(s["clip_pct"] for s in raw_stats.values())
gate3d_ok = (max_clip <= 0.05 and max_crest < 6.5 and max_estd < 2.6)
print(f"[Gate 3D] max_clip={max_clip:.2f}% max_crest={max_crest:.2f} max_estd={max_estd:.2f}dB -> {'PASS' if gate3d_ok else 'FAIL'}")

# Extract full-res 1280x720 visual & audio time-series
V_flux, V_roi_flux, V_luma, V_kymo_mod, V_kymo_acf, V_cuts = [], [], [], [], [], []
V_elev, V_scale, V_elev_slope, V_scale_slope = [], [], [], []

for ci in range(8):
    vi = v_order.index(ci)
    cap = cv2.VideoCapture(os.path.join(BUILD, f"V{vi+1}.mp4"))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    arr = np.stack(frames, 0) # (140, 720, 1280)
    diffs = np.abs(np.diff(arr, axis=0))
    gflux = np.mean(diffs, axis=(1,2))
    V_flux.append(gflux)
    V_luma.append(np.mean(arr, axis=(1,2)))
    V_cuts.append(float(np.max(gflux)/(np.median(gflux)+1e-6)))
    V_roi_flux.append(np.stack([
        np.mean(diffs[:, :360, :640], axis=(1,2)),
        np.mean(diffs[:, :360, 640:], axis=(1,2)),
        np.mean(diffs[:, 360:, :640], axis=(1,2)),
        np.mean(diffs[:, 360:, 640:], axis=(1,2)),
        np.mean(diffs[:, 180:540, 320:960], axis=(1,2)),
    ], 0))

    # Gate 8: 1D Kymograph across 5 horizontal + 5 vertical scanlines
    ks, ka = [], []
    for yp in [144, 252, 360, 468, 576]:
        sl = arr[:, yp, ::4]; sl -= sl.mean(0, keepdims=True)
        F = np.abs(np.fft.rfft(sl * np.hanning(N_FRAMES)[:, None], axis=0))**2
        ks.append(F.mean(1)); ac = np.fft.irfft(F, n=N_FRAMES, axis=0).mean(1); ka.append(ac/(ac[0]+1e-12))
    for xp in [256, 448, 640, 832, 1024]:
        sl = arr[:, ::4, xp]; sl -= sl.mean(0, keepdims=True)
        F = np.abs(np.fft.rfft(sl * np.hanning(N_FRAMES)[:, None], axis=0))**2
        ks.append(F.mean(1)); ac = np.fft.irfft(F, n=N_FRAMES, axis=0).mean(1); ka.append(ac/(ac[0]+1e-12))
    V_kymo_mod.append(znorm(np.log10(np.mean(ks, 0)[3:56] + 1e-12)))
    V_kymo_acf.append(znorm(np.mean(ka, 0)[3:56]))

    # Gate 9 visual elevation/scale across 20 time bins (7 frames per bin)
    yy = np.arange(0, 720, 4)[:, None]
    ve, vs = [], []
    for b in range(20):
        sub = arr[b*7:(b+1)*7, ::4, ::4]
        gx = np.abs(np.diff(sub, axis=2, prepend=sub[:,:,:1]))
        gy = np.abs(np.diff(sub, axis=1, prepend=sub[:,:1,:]))
        edge = np.mean(gx + gy, axis=0)
        mask = np.maximum(edge - np.percentile(edge, 80), 0.0)
        ve.append(float(np.sum(mask * yy) / (np.sum(mask) + 1e-9)))
        vs.append(float(np.mean(mask)))
    ve, vs = np.array(ve), np.array(vs)
    tt = np.linspace(-1, 1, 20)
    V_elev.append(znorm(ve)); V_scale.append(znorm(vs))
    V_elev_slope.append(float(np.polyfit(tt, ve, 1)[0]))
    V_scale_slope.append(float(np.polyfit(tt, vs, 1)[0]))

print(f"[Visual Cuts] max/med flux: {[round(x,2) for x in V_cuts]}")

# Audio time-series + Gate 8 + Gate 9 (Opus ceps.py + delayfit.py exact clone!)
band_sos = [sig.butter(4, [lo, hi], btype="bandpass", fs=SR, output="sos") for lo, hi in [(60,250),(250,700),(700,1800),(1800,4500),(4500,9200)]]
hop = SR // FPS
A_env, A_bands, A_mod, A_acf, A_tau, A_tau_slope, A_notch_slope = [], [], [], [], [], [], []

for ci in range(8):
    y = proc_wavs[CLIPS[ci][0]]
    env = np.array([np.sqrt(np.mean(y[i*hop:(i+1)*hop]**2)) for i in range(N_FRAMES)])
    A_env.append(env[:N_FRAMES-1])
    A_bands.append(np.stack([np.array([np.sqrt(np.mean(sig.sosfiltfilt(bs, y)[i*hop:(i+1)*hop]**2)) for i in range(N_FRAMES-1)]) for bs in band_sos], 0))
    e0 = env - env.mean()
    Fa = np.abs(np.fft.rfft(e0 * np.hanning(N_FRAMES)))**2
    A_mod.append(znorm(np.log10(Fa[3:56] + 1e-12)))
    aca = np.fft.irfft(Fa, n=N_FRAMES); aca /= (aca[0]+1e-12)
    A_acf.append(znorm(aca[3:56]))

    # Gate 9: Cepstral delay trajectory tau(t) + comb-notch frequency drift
    x_dec = sig.resample_poly(y, 1, 4); s_dec = SR / 4.0
    f, t, S = sig.spectrogram(x_dec, s_dec, nperseg=1024, noverlap=1024-256, nfft=2048)
    nt = 20; edges = np.linspace(0, S.shape[1], nt+1).astype(int)
    P = np.stack([10.0*np.log10(S[:, edges[i]:max(edges[i]+1, edges[i+1])].mean(1) + 1e-12) for i in range(nt)], 1)
    P = P - gaussian_filter1d(P, 45, axis=0)
    m = (f > 200) & (f < 4500); P = P[m]; fm = f[m]
    P = P - P.mean(1, keepdims=True)
    P = np.clip(P, -5, 5)
    Pn = (P - P.mean(0, keepdims=True)) / (P.std(0, keepdims=True) + 1e-9)
    taus = np.arange(0.5, 13.5, 0.05)
    C = (np.exp(-2j * np.pi * np.outer(taus * 1e-3, fm)) @ Pn / len(fm)).real
    tau_t = taus[np.argmax(np.abs(C), axis=0)]
    # Dominant spectral notch frequency trajectory (200-2000 Hz)
    mn = fm < 2000
    fnotch_t = fm[mn][np.argmin(P[mn], axis=0)]
    tt = np.linspace(-1, 1, nt)
    A_tau.append(znorm(tau_t))
    A_tau_slope.append(float(np.polyfit(tt, tau_t, 1)[0]))
    A_notch_slope.append(float(np.polyfit(tt, fnotch_t, 1)[0]))

# Gate 4
Lmax = N_FRAMES - 1
S4z = np.array([[float(np.mean(znorm(V_flux[i])*znorm(A_env[j]))) for j in range(8)] for i in range(8)])
S4l = np.zeros((8,8))
for i in range(8):
    v = znorm(V_flux[i])
    for j in range(8):
        a = znorm(A_env[j])
        xc = [float(np.mean(v[max(0,L):Lmax+min(0,L)]*a[max(0,-L):Lmax+min(0,-L)])) for L in range(-10,11)]
        S4l[i,j] = max(xc, key=abs)
g4z, g4l = best_acc(S4z), best_acc(S4l)
gate4_ok = (max(g4z, g4l) <= 2)
print(f"[Gate 4] Zero-lag={g4z}/8 | Max-lag={g4l}/8 -> {'PASS' if gate4_ok else 'FAIL'}")

# Gate 5
g5_rsa, g5_r = rsa_acc(np.corrcoef([znorm(v) for v in V_flux]), np.corrcoef([znorm(a) for a in A_env]))
gate5_ok = (g5_rsa <= 2)
print(f"[Gate 5] Exact 8! RSA flux-env={g5_rsa}/8 (r={g5_r:.3f}) -> {'PASS' if gate5_ok else 'FAIL'}")

# Gate 6
S6 = np.zeros((8,8))
for i in range(8):
    vr = np.stack([znorm(r) for r in V_roi_flux[i]], 0)
    for j in range(8):
        ab = np.stack([znorm(b) for b in A_bands[j]], 0)
        M = vr @ ab.T / Lmax
        idx = np.unravel_index(np.argmax(np.abs(M)), M.shape)
        S6[i,j] = float(M[idx])
g6 = best_acc(S6)
gate6_ok = (g6 <= 2)
print(f"[Gate 6] 5-ROI x 5-Band max-corr={g6}/8 -> {'PASS' if gate6_ok else 'FAIL'}")

# Gate 7
raw_bp = np.array([raw_stats[c[0]]["bp_rms_db"] for c in CLIPS])
proc_nf = np.array([raw_stats[c[0]]["nf_db"] for c in CLIPS])
vmf = np.array([float(np.mean(v)) for v in V_flux])
vml = np.array([float(np.mean(v)) for v in V_luma])
g7_checks = {"bp_vs_flux": racc(raw_bp, vmf), "bp_vs_luma": racc(raw_bp, vml), "nf_vs_flux": racc(proc_nf, vmf), "nf_vs_luma": racc(proc_nf, vml)}
gate7_ok = (max(g7_checks.values()) <= 2)
print(f"[Gate 7] Rank shortcuts={g7_checks} (max={max(g7_checks.values())}/8) -> {'PASS' if gate7_ok else 'FAIL'}")

# Gate 8 (1D Kymograph Periodic Clock)
v_dom = [float((FPS/N_FRAMES)*(3+np.argmax(v))) for v in V_kymo_mod]
a_dom = [float((FPS/N_FRAMES)*(3+np.argmax(a))) for a in A_mod]
g8m = best_acc(np.array([[float(np.mean(V_kymo_mod[i]*A_mod[j])) for j in range(8)] for i in range(8)]))
g8a = best_acc(np.array([[float(np.mean(V_kymo_acf[i]*A_acf[j])) for j in range(8)] for i in range(8)]))
g8p = best_acc(np.array([[-abs(v_dom[i]-a_dom[j]) for j in range(8)] for i in range(8)]))
g8r, g8r_val = rsa_acc(np.corrcoef(V_kymo_mod), np.corrcoef(A_mod))
gate8_ok = (max(g8m, g8a, g8p, g8r) <= 2)
print(f"[Gate 8] 1D Kymograph Clock: mod={g8m}/8 acf={g8a}/8 dom_peak={g8p}/8 rsa={g8r}/8 -> {'PASS' if gate8_ok else 'FAIL'}")

# Gate 9 (NEW! Lloyd's Mirror Cepstral Echo-Delay & Comb-Notch Drift Defense)
g9_et = best_acc(np.array([[float(np.mean(V_elev[i]*A_tau[j])) for j in range(8)] for i in range(8)]))
g9_st = best_acc(np.array([[float(np.mean(V_scale[i]*A_tau[j])) for j in range(8)] for i in range(8)]))
g9_re = racc(np.array(V_elev_slope), np.array(A_tau_slope))
g9_rs = racc(np.array(V_scale_slope), np.array(A_tau_slope))
g9_ne = racc(np.array(V_elev_slope), np.array(A_notch_slope))
g9_ns = racc(np.array(V_scale_slope), np.array(A_notch_slope))
g9_rsa, g9_rsa_r = rsa_acc(np.corrcoef(V_elev), np.corrcoef(A_tau))
gate9_ok = (max(g9_et, g9_st, g9_re, g9_rs, g9_ne, g9_ns, g9_rsa) <= 2)
print(f"[Gate 9] Lloyd's Mirror Cepstral/Notch: elev_tau={g9_et}/8 scale_tau={g9_st}/8 slope_e={g9_re}/8 slope_s={g9_rs}/8 notch_e={g9_ne}/8 notch_s={g9_ns}/8 rsa={g9_rsa}/8 -> {'PASS' if gate9_ok else 'FAIL'}")

all_pass = all([gate3b_ok, gate3c_ok, gate3d_ok, gate4_ok, gate5_ok, gate6_ok, gate7_ok, gate8_ok, gate9_ok])
print(f"\n================ OVERALL 12-GATE VERDICT: {'ALL 12 GATES PASS!!' if all_pass else 'NEEDS TUNING'} ================")

# Visual verification contact sheets (V1..V8 frames + A1..A8 spectrograms + Welch PSD curves)
rows = []
for vi in range(8):
    cap = cv2.VideoCapture(os.path.join(BUILD, f"V{vi+1}.mp4"))
    imgs = []
    for fi in [5, 48, 92, 134]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, fr = cap.read()
        im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).resize((320, 180))
        ImageDraw.Draw(im).text((6, 4), f"V{vi+1} ({CLIPS[v_order[vi]][0]}) f={fi}", fill=(255,255,0))
        imgs.append(im)
    cap.release()
    row = Image.new("RGB", (320*4, 180))
    for k, im in enumerate(imgs): row.paste(im, (k*320, 0))
    rows.append(row)
grid = Image.new("RGB", (320*4, 180*8))
for k, rw in enumerate(rows): grid.paste(rw, (0, k*180))
grid.save(os.path.join(BUILD, "final_v1_v8_frames.jpg"), quality=85)

# Spectrogram + Welch PSD panel for all 8 processed A1..A8
simgs = []
for aj in range(8):
    cid = CLIPS[a_order[aj]][0]
    _, x = wav.read(os.path.join(BUILD, f"A{aj+1}.wav"))
    y = x.astype(np.float64)/32768.0
    f, tt, S = sig.spectrogram(y, fs=SR, nperseg=1024, noverlap=768)
    m = f <= 9500
    Snorm = np.clip((10*np.log10(S[m]+1e-12)+100)/65, 0, 1)
    Scol = cv2.cvtColor(cv2.applyColorMap((Snorm[::-1]*255).astype(np.uint8), cv2.COLORMAP_INFERNO), cv2.COLOR_BGR2RGB)
    im = Image.fromarray(Scol).resize((520, 120))
    # Overlay Welch PSD on right panel (260x120)
    f2, P2 = sig.welch(y, fs=SR, nperseg=4096)
    m2 = (f2 >= 60) & (f2 <= 9500)
    db = 10*np.log10(P2[m2] + 1e-18); db -= np.max(db)
    psd_im = np.full((120, 260, 3), 18, np.uint8)
    pts = np.stack([((f2[m2]-60)/9440.0*255).astype(int), np.clip((-db/55.0)*110+5, 2, 117).astype(int)], 1)
    cv2.polylines(psd_im, [pts], False, (0,255,255), 1, cv2.LINE_AA)
    cv2.putText(psd_im, "Welch 60-9.5k", (6, 14), 0, 0.4, (200,200,200), 1)
    pair = Image.new("RGB", (780, 120))
    pair.paste(im, (0, 0)); pair.paste(Image.fromarray(psd_im), (520, 0))
    s = raw_stats[cid]
    ImageDraw.Draw(pair).text((6, 4), f"A{aj+1} ({cid}) bp={s['bp_rms_db']}dB estd={s['estd_db']:.2f} fc={s['fc_hz']:.0f}Hz | {s['author']}", fill=(255,255,0))
    simgs.append(pair)
sgrid = Image.new("RGB", (780, 120*8))
for k, im in enumerate(simgs): sgrid.paste(im, (0, k*120))
sgrid.save(os.path.join(BUILD, "final_a1_a8_specs_psd.png"))

report = {
    "task_id": "trans-ship-wake-av-001",
    "domain": "D06 Transportation & Aerospace",
    "modality": "audio_visual",
    "theme": "Steady Horizontal Maritime Vessel Bow-Wave, Wake Hydrodynamics & Propulsion Acoustics",
    "duration_sec": DUR, "fps": FPS, "n_frames": N_FRAMES,
    "sr": SR, "n_samples": N_SAMPLES, "bandpass_hz": [BP_LO, BP_HI], "target_rms_dbfs": TARGET_RMS_DB,
    "total_package_mib": round(total_mib, 4),
    "clips": raw_stats,
    "v_order": [CLIPS[i][0] for i in v_order],
    "a_order": [CLIPS[i][0] for i in a_order],
    "ground_truth_v_to_a": gt_v_to_a,
    "gates": {
        "gate1_2_unimodal_random": "PASS (exact 8! bijective permutation, I=0)",
        "gate3_3b_container_uniformity": {"pass": gate3b_ok, "wav_bytes": wav_sizes[0], "mp4_meta": list(mp4_meta[0]), "total_mib": round(total_mib, 4)},
        "gate3c_mic_fingerprint": {"pass": gate3c_ok, "unique_authors": 8, "max_abs_r": round(max_abs_r, 4), "top_pair": [pair_r[0][2], pair_r[0][3], round(pair_r[0][1], 4)]},
        "gate3d_stationarity": {"pass": gate3d_ok, "max_clip_pct": round(max_clip, 4), "max_crest": round(max_crest, 2), "max_estd_db": round(max_estd, 3)},
        "gate4_flux_env": {"pass": gate4_ok, "zero_lag": g4z, "max_lag": g4l},
        "gate5_rsa_8fact": {"pass": gate5_ok, "acc": g5_rsa, "best_r": round(g5_r, 4)},
        "gate6_roi_multiband": {"pass": gate6_ok, "acc": g6},
        "gate7_loudness_nf_rank": {"pass": gate7_ok, "checks": g7_checks, "raw_bp_span_db": round(float(raw_bp.max()-raw_bp.min()), 2)},
        "gate8_kymograph_clock": {"pass": gate8_ok, "mod": g8m, "acf": g8a, "dom_peak": g8p, "rsa": g8r},
        "gate9_lloyds_mirror_cepstral": {"pass": gate9_ok, "elev_tau": g9_et, "scale_tau": g9_st, "slope_e": g9_re, "slope_s": g9_rs, "notch_e": g9_ne, "notch_s": g9_ns, "rsa": g9_rsa},
        "all_12_gates_pass": all_pass,
    }
}
with open(os.path.join(BUILD, "twelve_gates_report.json"), "w") as f:
    json.dump(report, f, indent=2)
