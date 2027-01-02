"""Rebuild the entire uniform-cadence run from local JAXA ONC-W1 FITS/XML pairs."""
from pathlib import Path
import argparse
from datetime import datetime, timedelta
import hashlib
import json
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def images(src):
    entries = json.loads(Path(__file__).with_name("source.json").read_text(encoding="utf8"))
    frames = []
    t0 = None
    for j, entry in enumerate(entries["frames"]):
        fit = src / (entry["product"] + ".fit")
        xml = fit.with_suffix(".xml")
        if (sha(fit), sha(xml)) != (entry["fit_sha256"], entry["xml_sha256"]):
            raise RuntimeError(f"wrong observation: {fit}")
        tree = ET.parse(xml)
        off = int(tree.findall(".//{*}offset")[-1].text)
        raw = np.frombuffer(fit.read_bytes(), dtype=">f4", offset=off, count=1024**2)
        frames.append(np.rot90(raw.reshape(1024, 1024).astype("f"))[416:640, 192:640])
        t = datetime.fromisoformat(tree.find(".//{*}observation_date_time").text.replace("Z", "+00:00"))
        t -= timedelta(seconds=1.2)   # Scholten et al., section 2.3
        if j == 0:
            t0 = t
        if abs((t - t0).total_seconds() - 32*j) > .01:
            raise ValueError("cadence check failed")
    if len(frames) != 17:
        raise ValueError("missing exposures")
    a = np.stack(frames)
    return np.uint8(np.clip(np.rint(a / np.percentile(a, 99.9) * 255), 0, 255))


def key():
    # Timing anchors in Scholten et al. 2019, sections 2.3 and 4 and Table A.1.
    # The table's UTC epoch rounds the first exposure to the nearest tenth.
    epoch = datetime.fromisoformat("2018-10-03T01:59:39.5")
    release = datetime.fromisoformat("2018-10-03T01:57:19.16")
    cp1 = release + timedelta(seconds=354.69)
    cp2 = cp1 + timedelta(seconds=7.25)
    cp3 = cp2 + timedelta(seconds=119.5)
    return {"seconds": [(t-epoch).total_seconds() for t in (cp1, cp3)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    dest = args.destination
    (dest / "assets").mkdir(parents=True, exist_ok=False)
    for j, a in enumerate(images(args.source)):
        Image.fromarray(a).save(dest / "assets" / f"view{j:02d}.png", compress_level=5)
    (dest / "gt.json").write_text(json.dumps(key(), indent=2) + "\n", encoding="utf-8")
