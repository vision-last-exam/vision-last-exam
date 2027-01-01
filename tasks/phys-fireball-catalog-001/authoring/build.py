"""Build from the two spreadsheets and the raw optical and waveform files.
Flatten the selected members from the release into one input directory.
Use Python 3.11, NumPy, Pillow. The provided provenance lists the basenames.
"""

from pathlib import Path
import re, io, zipfile, sys, random, csv, json
from datetime import datetime, timezone
import itertools
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image


def readxlsx(path):
    with zipfile.ZipFile(path) as z:
        st = [
            "".join(a.itertext()) for a in ET.fromstring(z.read("xl/sharedStrings.xml"))
        ]
        table = ET.fromstring(z.read("xl/workbook.xml"))
        for j, tab in enumerate(table.findall(".//{*}sheet"), 1):
            rows = []
            for row in ET.fromstring(z.read(f"xl/worksheets/sheet{j}.xml")).findall(
                ".//{*}row"
            ):
                out = {}
                for v in row.findall("{*}c"):
                    val = v.findtext("{*}v")
                    if val is not None:
                        out[re.sub(r"\d+", "", v.attrib["r"])] = (
                            st[int(val)] if v.attrib.get("t") == "s" else val
                        )
                if out:
                    rows.append(out)
            yield tab.attrib["name"], rows


def params(path):
    b = path.read_bytes()
    assert b[:3] == b"PLT"
    return np.frombuffer(b[36:164], "<f8")[:13]


def sky(p, x, y, xc=320, yc=240):
    a0, x0, y0, A, F, C, V, S, D, P, Q, e, E = p
    x = x - xc - x0
    y = yc - y - y0
    r = C * (np.hypot(x, y) + A * y * np.cos(F - a0) - A * x * np.sin(F - a0))
    u = V * r + S * np.expm1(D * r) + P * np.expm1(Q * r * r)
    b = a0 - E + np.arctan2(y, x)
    z = np.arccos(np.cos(u) * np.cos(e) - np.sin(u) * np.sin(e) * np.cos(b))
    alt = np.pi / 2 - z
    a = E + np.arctan2(
        np.sin(b) * np.sin(u), np.sin(u) * np.cos(e) * np.cos(b) + np.cos(u) * np.sin(e)
    )
    return np.rad2deg(alt), np.rad2deg(a + np.pi) % 360


def table(k=1):
    with zipfile.ZipFile(D / "tables.zip") as z:
        _, rows = next(iter(readxlsx(io.BytesIO(z.read(z.namelist()[k])))))
        return {
            v["A"]: v
            for v in rows[3:]
            if v["A"].startswith("2006") and (k == 0 or v.get("J") == "1")
        }


def key(event):
    return D / (event[:8] + "." + event[9:11] + "0000.ELFO")


def loc(event):
    lines = Path(str(key(event)) + ".site").read_text().splitlines()
    return np.array(
        [
            [float(a) for a in s.split()[3:6]]
            for s in lines
            if s[:5] in {"ELFO1", "ELFO2", "ELFO3", "ELFO4"}
        ]
    )


def wave(event):
    f = Path(str(key(event)) + ".w")
    if not f.exists():
        return
    import datetime

    ts = (
        datetime.datetime.strptime(event[:11], "%Y%m%d_%H")
        .replace(tzinfo=datetime.timezone.utc)
        .timestamp()
    )
    values = np.full((4, 360000), np.nan)
    d = f.with_suffix(".wfdisc")
    if not d.exists():
        return
    for line in d.read_text().splitlines():
        v = line.split()
        assert float(v[8]) == 100 and v[13] == "s4" and v[16] == f.name
        idx = int(v[0][-1]) - 1
        data = np.fromfile(f, dtype=">i4", count=int(v[7]), offset=int(v[17]))
        beg = round(100 * (float(v[2]) - ts))
        values[idx, beg : beg + len(data)] = data
    return values


def arrival(row):
    return int(row["H"]) * 60 + int(row["I"]) + float(row["AS"])


def proj(lla):
    d = lla - lla[0]
    return np.stack(
        (d[:, 1] * np.cos(np.deg2rad(lla[0, 0])) * 111.32, d[:, 0] * 111.1), axis=1
    )


def dump(path, values):
    path.write_text(json.dumps(values, indent=1) + "\n")


def build(d, out):
    global D
    D = d
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=False)
    sci, obs = table(0), table(1)
    assert len(obs) == 6 and all(e in sci for e in obs)
    seq = sorted(obs)
    images = []
    for e in seq:
        for n in sci[e]["AF"]:
            images.append((e, n))
    assert len(images) == 17
    random.Random(65322).shuffle(seq)
    random.Random(871779).shuffle(images)
    regions = {}
    for f in d.glob("2006*-obs.dat"):
        for t in f.read_text().splitlines():
            a = t.split()
            if len(a) == 5 and a[0] in "12345" and float(a[1]) < 0:
                lt = [float(a[2]), float(a[1]), float(a[3])]
                assert a[0] not in regions or lt == regions[a[0]]
                regions[a[0]] = lt
    assert len(regions) == 5
    report = {"images": {}, "signals": {}}
    cal = {}
    sensors = loc(seq[0])
    labels = "ABCDEF"
    packet = {
        "station": dict(sorted(regions.items())),
        "array": sensors.tolist(),
        "cameras": {},
        "delay_seconds": {},
    }
    for j, e in enumerate(seq):
        label = labels[j]
        row = obs[e]
        value = wave(e)
        assert np.allclose(loc(e), sensors)
        at = int(round(100 * arrival(row)))
        pulse = value[:, at - 1000 : at + 1000]
        assert pulse.shape == (4, 2000) and np.all(np.isfinite(pulse))
        pulse = pulse - np.rint(np.mean(pulse, axis=1, keepdims=True))
        np.savetxt(assets / (label + ".csv"), pulse.T, delimiter=",", fmt="%d")
        packet["delay_seconds"][label] = round(float(row["AS"]) / 10) * 10
        report["signals"][label] = {
            "station_file": key(e).name + ".site",
            "waveform": key(e).name + ".w",
            "segments": key(e).name + ".wfdisc",
            "utc": e,
            "center": at,
        }
    gt = []
    for j, (e, n) in enumerate(images):
        pat = re.compile(f"ev_{e[:13]}.*_0{n}[Ae]?$")

        def single(ext):
            hit = [f for f in d.glob("*." + ext) if pat.fullmatch(f.stem)]
            assert len(hit) == 1
            return hit[0]

        png, plt, txt = map(single, ("png", "plt", "txt"))
        code = f"S{j + 1:02}"
        im = Image.open(png)
        assert im.size == (640, 480) and im.mode == "L"
        # Original time stamp block.
        ar = np.array(im)
        ar[:27, :263] = 0
        Image.fromarray(ar).save(assets / (code + ".png"))
        x, y = np.meshgrid(np.arange(0, 641, 32), np.arange(0, 481, 32))
        h, a = np.deg2rad(sky(params(plt), x, y))
        comp = np.stack([np.sin(a) * np.cos(h), np.cos(a) * np.cos(h), np.sin(h)], -1)
        np.savetxt(
            assets / (code + ".csv"), comp.reshape(-1, 3), delimiter=",", fmt="%.6f"
        )
        packet["cameras"][code] = n
        report["images"][code] = {
            "utc": e,
            "png": png.name,
            "plate": plt.name,
            "detection": txt.name,
        }
        gt.append(labels[seq.index(e)])
    station_id = "".join(packet.pop("cameras").values())
    dump(assets / "survey.json", packet)
    dump(out / "members.json", report)
    dump(out / "gt.json", {"association": "".join(gt), "sites": station_id})
    print(
        " ".join(
            f"{f}:{station_id[int(f[1:]) - 1]} {r['utc'][4:12]}"
            for f, r in report["images"].items()
        )
    )
    print(seq, packet["delay_seconds"], gt)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
