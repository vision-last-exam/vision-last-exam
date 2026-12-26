"""Rebuild from NIST measurement records in a separate output tree."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile

import cv2
import imageio_ffmpeg
import numpy as np
from scipy.ndimage import distance_transform_edt

BASE = "https://tsapps.nist.gov/NRBTD/Studies/"
STUDY = "c09aaa86-5d60-4acb-9031-46dad2c0ad32"


def get(cache, filename, endpoint):
    path = cache / filename
    if not path.exists():
        part = path.with_suffix(".part")
        subprocess.run(["curl", "-fLsS", "--retry", "3", "--max-time", "300",
                        BASE + endpoint, "-o", str(part)], check=True)
        part.replace(path)
    return path


def check_catalog(cache, row):
    """Verify study -> barrel -> specimen -> NIST measurement, including land number."""
    fid, bid, mid = (row[k + "_id"] for k in ("firearm", "bullet", "measurement"))
    barrel, bullet, land = (row[k] for k in ("barrel", "bullet", "land"))
    study = get(cache, "study.html", "Studies/Details/" + STUDY).read_text()
    assert f'Firearm/Details/{fid}">Hamby 252 Brl{barrel}</a>' in study
    gun = get(cache, fid + ".html", "Firearm/Details/" + fid).read_text()
    assert f'Bullet/Details/{bid}">Brl{barrel} Bullet {bullet}</a>' in gun
    specimen = get(cache, bid + ".html", "Bullet/Details/" + bid).read_text()
    entries = [tr for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", specimen, re.S)
               if "BulletMeasurement/Details/" + mid in tr]
    assert len(entries) == 1
    cells = " ".join(re.sub("<[^>]+>", " ", entries[0]).split())
    assert f"Approved True Zheng, Xiaoyu 3D Topography Land Engraved Area {land} " in cells


def height_map(path):
    with zipfile.ZipFile(path) as source:
        xml = ET.fromstring(source.read("main.xml"))
        assert xml.findtext(".//Record2/Creator") == "Xiaoyu Zheng"
        assert xml.findtext(".//Record2/Instrument/Model") == "usurf"
        assert xml.findtext(".//CZ/DataType") == "D"
        assert all(float(xml.findtext(f".//C{k}/Increment")) == 1.5625e-6 for k in "XY")
        assert float(xml.findtext(".//CZ/Increment")) == 1.0
        assert float(xml.findtext(".//CZ/Offset")) == 0.0
        shape = tuple(int(xml.findtext(".//Size" + axis)) for axis in "YX")
        raw = source.read(xml.findtext(".//PointDataLink"))
    return np.frombuffer(raw, dtype="<f8").reshape(shape) * 1e6


SIDE = 320
FRAMES = 18
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def pose(mid, field=0):
    # A fresh stream for every measurement. Neither label nor clip index enters.
    if field:
        mid = f"{mid}/{field}"
    seed = int.from_bytes(hashlib.sha256(("flash-stage-2/" + mid).encode()).digest()[:8], "big")
    rng = np.random.default_rng(seed)
    u = rng.uniform
    return rng, dict(angle=u(0, 360), pitch=u(.90, 1.05), dx=u(-64, 64), dy=u(-34, 34))


def reflectance(shape, rng, angle):
    """Simulate independent soot, discoloration and metal roughness per surface."""
    size = shape[0]
    def noise(n):
        return cv2.resize(rng.standard_normal((n, n), dtype=np.float32), shape, interpolation=cv2.INTER_CUBIC)

    def streaks(width, length, heading):
        field = rng.standard_normal((size*2, size*2), dtype=np.float32)
        field = cv2.GaussianBlur(field, (0, 0), length, sigmaY=width)
        rot = cv2.getRotationMatrix2D((size, size), heading, 1)
        crop = cv2.warpAffine(field, rot, field.shape)[size//2:size*3//2, size//2:size*3//2]
        return crop / crop.std()

    coat = .68*noise(9) + .42*noise(32) + .35*noise(62)
    for side in (-1, 1):
        texture = streaks(rng.uniform(.9, 2.3), rng.uniform(13, 30),
                          angle + side*rng.uniform(26, 71))
        coat -= 1.6 * np.maximum(0, texture - .55)
    soot = np.zeros(shape, np.float32)
    for _ in range(155):
        center = tuple(map(int, rng.integers(0, size, 2)))
        cv2.circle(soot, center, int(rng.integers(1, 8)), float(rng.uniform(.6, 2.4)), -1)
    coat -= cv2.GaussianBlur(soot, (0, 0), .9)
    rho = .45 + .55 / (1 + np.exp(-2*(coat + .85)))
    roughness = np.clip(1 + .35*noise(24) + .25*noise(85), .35, 1.65)
    # Angular spread of unresolved metal facets around the measured normal.
    def facet():
        return .058 * noise(40) + .042 * noise(116)
    return rho, roughness, facet(), facet()


def lights(rng):
    # Independent randomized stratification keeps both nine-flash sets well lit.
    lamps = np.empty((18, 3))
    for parity in (0, 1):
        az = rng.uniform(0, 2*np.pi) + np.arange(9)*2*np.pi/9 + rng.uniform(-.26, .26, 9)
        el = np.r_[rng.uniform(8, 16, 2), rng.uniform(16, 38, 5), rng.uniform(49, 58, 2)]
        lamps[parity::2] = np.stack([rng.permutation(az), np.deg2rad(rng.permutation(el)),
                                      rng.uniform(.55, 1.55, 9)], axis=1)
    return lamps


def render(z, mid, field=0):
    rng, p = pose(mid, field)
    # Native X3P axes have a common pitch of 1.5625 micrometres.
    mid_y = len(z) // 2
    z = z[mid_y-330:mid_y+330].astype(np.float32)
    mask = np.isfinite(z)
    nearest = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    z = z[tuple(nearest)]
    # Apply the stage pose in object space, before the moving light is evaluated.
    center = (SIDE - 1) / 2
    y, x = np.indices((SIDE, SIDE), dtype=np.float32) - center
    theta = np.deg2rad(p["angle"])
    c, s = np.float32(np.cos(theta) * p["pitch"]), np.float32(np.sin(theta) * p["pitch"])
    u = x*c - y*s + np.float32(z.shape[1]/2 + p["dx"])
    v = x*s + y*c + np.float32(z.shape[0]/2 + p["dy"])
    radius = np.sqrt(x*x + y*y)
    active = radius < center - 2
    assert u[active].min() >= 0 and u[active].max() < z.shape[1]-1
    support = cv2.remap(mask.astype(np.uint8), u, v, cv2.INTER_NEAREST)
    z = cv2.remap(z, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    z = cv2.GaussianBlur(z, (5,5), .65)
    pixel_um = 1.5625 * p["pitch"]
    dx = -cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3, scale=1/(8*pixel_um))
    dy = -cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3, scale=1/(8*pixel_um))
    nz = (1 + dx*dx + dy*dy)**(-.5)
    nx, ny = dx*nz, dy*nz
    iris = np.clip((center - 2 - radius)/2, 0, 1) * support
    iris *= 1 - .16*(radius/center)**2
    rho, gloss, tx, ty = reflectance(z.shape, rng, p["angle"])
    sx, sy = dx + tx, dy + ty
    sz = (1 + sx*sx + sy*sy)**(-.5)
    sx, sy = sx*sz, sy*sz
    for az, el, exposure in lights(rng):
        lx, ly, lz = np.float32([np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)])
        # Sample the horizon towards the source, for hard cast shadows.
        blocked = np.full_like(z, -1)
        for distance in (2, 4, 6, 9, 13, 18, 25, 34, 46, 62, 83, 110):
            i, j = round(distance*np.sin(az)), round(distance*np.cos(az))
            dest = np.s_[max(0,-i):min(SIDE,SIDE-i), max(0,-j):min(SIDE,SIDE-j)]
            src = np.s_[max(0,i):min(SIDE,SIDE+i), max(0,j):min(SIDE,SIDE+j)]
            dz = z[src] - z[dest] - np.float32(pixel_um*np.hypot(i,j)*np.tan(el))
            np.maximum(blocked[dest], dz, out=blocked[dest])
        dot = nx*lx + ny*ly + nz*lz
        visibility = (blocked <= 0) & (dot > 0)
        half_dot = np.clip((lx*sx+ly*sy+(lz+1)*sz)/np.float32(np.sqrt(2+2*lz)), 0, 1)
        spec = 13500 * gloss * half_dot**71
        intensity = 5 + np.float32(exposure) * visibility * (215*rho*dot + spec)
        intensity = cv2.GaussianBlur(intensity, (3, 3), .48)
        noise = rng.standard_normal(z.shape, dtype=np.float32) * np.sqrt(.7 + .012*intensity)
        yield np.clip(np.rint((intensity + noise)*iris), 0, 255).astype(np.uint8)


def encode_clip(path, mid, stream, field=0):
    frames = b"".join(frame.tobytes() for frame in render(height_map(path), mid, field))
    cmd = [FFMPEG, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray",
           "-s", f"{SIDE}x{SIDE}", "-r", str(FRAMES), "-i", "-", "-an", "-c:v", "libx264",
           "-threads", "1", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-x264-params", f"keyint={FRAMES}:min-keyint={FRAMES}:scenecut=0:bframes=0:open-gop=0",
           "-bsf:v", "filter_units=remove_types=6", "-f", "h264", str(stream)]
    subprocess.run(cmd, input=frames, check=True)


def mux(streams, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "h264", "-r", str(FRAMES),
           "-i", "-", "-map", "0:v:0", "-an", "-map_metadata", "-1", "-map_chapters", "-1",
           "-c:v", "copy", "-fflags", "+bitexact", "-metadata:s:v:0", "handler_name=",
           "-movflags", "+faststart", str(target)]
    subprocess.run(cmd, input=b"".join(p.read_bytes() for p in streams), check=True)


def package(entries, streams, out):
    assert len(entries) == len({r["measurement_id"] for r in entries}) == 112
    assert len({r["x3p_sha256"] for r in entries}) == 112
    assert not {r["bullet_id"] for r in entries[:48]} & {r["bullet_id"] for r in entries[48:]}
    known, assignments = {}, {}
    for k, row in enumerate(entries):
        assert int(row["start_frame"]) == k * FRAMES
        if k < 48:
            label = "ABCDEFGH"[k // 6]
            assert row["view"] == label + str(k % 6 + 1)
            assert known.setdefault(row["barrel"], label) == label
        else:
            assert row["view"] == f"Q{k-47:02}"
            assignments[row["view"]] = known.get(row["barrel"], "OUT")
    assert len(known) == 8 and len(set(known.values())) == 8
    dest = out / "environment/assets/inspection_reel.mp4"
    mux(streams, dest)
    assert dest.stat().st_size <= 26 * 1024**2
    gt = json.dumps({"assignments": assignments}, indent=2, sort_keys=True) + "\n"
    (out / "tests").mkdir(exist_ok=True)
    (out / "tests/gt.json").write_text(gt)
    (out / "solution").mkdir(exist_ok=True)
    solve = out / "solution/solve.sh"
    solve.write_text('#!/usr/bin/env bash\nset -euo pipefail\n'
                     'mkdir -p "${VLE_WORKSPACE_DIR:-/workspace}"\n'
                     'cat <<\'EOF\' > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json"\n'
                     + gt + 'EOF\n')
    solve.chmod(0o755)
    print(len(entries), "views,", dest.stat().st_size, "bytes")


def build(cache, out):
    cv2.setNumThreads(1)
    cache.mkdir(parents=True, exist_ok=True)
    with Path(__file__).with_name("measurements.csv").open() as file:
        records = list(csv.DictReader(file))
    streams = []
    for row in records:
        check_catalog(cache, row)
        mid = row["measurement_id"]
        source = get(cache, mid + ".x3p", "BulletMeasurement/DownloadMeasurement/" + mid)
        assert hashlib.sha256(source.read_bytes()).hexdigest() == row["x3p_sha256"]
        stream = cache / (mid + ".h264")
        encode_clip(source, mid, stream, int(row["field"]))
        streams.append(stream)
    package(records, streams, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.cache.resolve(), args.output.resolve())
