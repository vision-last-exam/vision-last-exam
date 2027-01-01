"""Use MetPy to decode original scans. Rebuild before packaging, never at test time."""

import datetime as dt
import hashlib
import json
import os
import random
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

HEIGHT = np.arange(200, 5001, 100)
STATION = "USM00074455"


def soundings(archive):
    with zipfile.ZipFile(archive) as z, z.open(STATION + "-data.txt") as stream:
        for header in stream:
            if not header.startswith(b"#" + STATION.encode()):
                raise ValueError("invalid IGRA station")
            lines = [next(stream) for _ in range(int(header[32:36]))]
            if not 2019 <= int(header[13:17]) <= 2025:
                continue
            try:
                nominal = dt.datetime(*map(int, header[12:26].split()))
                release = nominal.replace(
                    hour=int(header[27:29]), minute=int(header[29:31])
                )
            except ValueError:
                continue
            if nominal.hour != 0:
                continue
            if release - nominal > dt.timedelta(hours=12):
                release -= dt.timedelta(days=1)
            if nominal - release > dt.timedelta(hours=12):
                release += dt.timedelta(days=1)
            block = np.array(
                [
                    (int(line[16:21]), int(line[40:45]), int(line[46:51]) / 10)
                    for line in lines
                ]
            )
            h, deg, speed = block.T
            valid = (h >= 200) & (deg >= 0) & (speed >= 0)
            h = h[valid] - 259  # antenna is 29 m above station at 230 m AMSL
            if len(h) < 12 or h[0] > 200 or h[-1] < 5000:
                continue
            u = -speed[valid] * np.sin(np.deg2rad(deg[valid]))
            v = -speed[valid] * np.cos(np.deg2rad(deg[valid]))
            uv = np.column_stack([np.interp(HEIGHT, h, u), np.interp(HEIGHT, h, v)])
            mean = np.linalg.norm(uv[HEIGHT <= 3200], axis=1).mean()
            if 19 <= mean < 29:
                yield release, np.round(uv, 2).tolist()


INPUTS = {
    "KDVN20240521_230221_V06": "4778708d20fa76fa03592674a2a7c34712d6a07b74909deb5303ce43631b0c04",
    "KDVN20240521_230802_V06": "7447866914ad382f19c1c54ac8a0fc778d862723dcc91dba8f82aafd821d26d9",
    "KDVN20240521_231343_V06": "ac83860e91d0dc4ffd450e3bdd1dc16460401704082f45bf846387be2c5f9006",
    "KDVN20240521_231906_V06": "1296915e257907bdfdcdd0c0d94a668b82fb01d6aed59ca37ba575ac95fa5f68",
    "KDVN20240521_232430_V06": "00e435f26dac220a7da90a8070385b88768e075393e6ab8d5f6c5739688a6b40",
}


def build(folder, archive, dest, seed=4935817):
    from metpy.io import Level2File

    rng = random.Random(seed)
    launches = list(soundings(archive))
    rng.shuffle(launches)
    assert len(launches) == 174
    ids = list(range(1, 56))
    rng.shuffle(ids)
    files = {}
    scans = []
    timestamps = []
    for name, sha in INPUTS.items():
        (f,) = folder.rglob(name)
        assert hashlib.sha256(f.read_bytes()).hexdigest() == sha
        vol = Level2File(str(f))
        timestamps.append(vol.dt)
        rows = []
        az = []
        els = []
        for sweep in vol.sweeps:
            if len(sweep) != 360 or b"VEL" not in sweep[0][-1]:
                continue
            first = sweep[0][0].az_angle
            az.append(first)
            els.append(np.mean([r[0].el_angle for r in sweep]))
            err = np.array([r[0].az_angle for r in sweep]) - first - np.arange(360)
            assert abs((err + 180) % 360 - 180).max() < 0.2
            hdr = sweep[0][-1][b"VEL"][0]
            assert hdr.first_gate == 2.125 and hdr.gate_width == 0.25
            v = np.stack([r[-1][b"VEL"][1][:240] for r in sweep])
            z = np.where(np.isfinite(v), 128 + 2 * v, 0)
            assert z.shape == (360, 240) and (z == z.astype("uint8")).all()
            idx = ids.pop()
            files[idx] = z.astype("uint8")
            rows.append(idx)
        assert len(rows) == 11 and min(np.diff(els)) > 0
        scans.append(rows)
        print(name, np.round(els, 2), np.round(np.diff(az) % 360, 2))
    assert timestamps == sorted(timestamps)
    active = [
        i
        for i, (time, _) in enumerate(launches, 1)
        if timestamps[0] <= time <= timestamps[-1]
    ]
    assert len(active) == 1
    sector_ids = list(range(1, 221))
    rng.shuffle(sector_ids)
    sectors = {}
    table = []
    for volume in scans:
        row = []
        for sweep in volume:
            row.append([])
            for block in np.split(files[sweep], 4):
                i = sector_ids.pop()
                sectors[i] = block
                row[-1].append(i)
        table.append(row)
    print("Surviving reference sector", table[0][6][0])
    files = sectors
    scans = table
    target = dest / "environment/assets"
    target.mkdir(parents=True, exist_ok=True)
    for i, z in sorted(files.items()):
        path = target / f"s{i:03}.png"
        Image.fromarray(z).save(path, compress_level=0)
        os.utime(path, (1609459200, 1609459200))
    (target / "flights.json").write_text(
        json.dumps([p for _, p in launches], separators=(",", ":")) + "\n"
    )
    (dest / "tests").mkdir(exist_ok=True)
    (dest / "tests/gt.json").write_text(
        json.dumps(dict(flight=active[0], volumes=scans), indent=2) + "\n"
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:4]), *map(int, sys.argv[4:]))
