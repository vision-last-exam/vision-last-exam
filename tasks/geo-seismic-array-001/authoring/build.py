"""Rebuild public panels and private references into a fresh output directory."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np
import obspy
import requests
from PIL import Image, ImageDraw

RECORDS = json.loads(Path(__file__).with_name("records.json").read_text())
LAT, LON = 38.4, -121.6
WIDTH, STRIP = 2100, 97


def source(name, record, cache):
    path = cache / name
    if not path.exists():
        response = requests.get(record["url"], timeout=90)
        response.raise_for_status()
        path.write_bytes(response.content)
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError(f"{path}: archive response changed; inspect before use")
    return path


def geography(record):
    return float(record["latitude"]), float(record["longitude"])


def verify_catalogues(cache):
    events = source("catalog.csv", RECORDS["event_query"], cache)
    stations = source("stations.txt", RECORDS["station_query"], cache)
    catalogue = {r["id"]: r for r in csv.DictReader(events.read_text().splitlines())}
    inventory = list(csv.reader(stations.read_text().splitlines(), delimiter="|"))
    for key, record in RECORDS["events"].items():
        assert all(catalogue[key][k] == v for k, v in record.items() if k not in {"sha256", "url"})
    for name, site in RECORDS["stations"].items():
        channel = ["NC", name, site["location"], "HHZ"]
        positions = {(r[4], r[5]) for r in inventory if r[:4] == channel}
        assert positions == {(site["latitude"], site["longitude"])}


def coordinate(site):
    lat, lon = geography(site)
    x = 6371 * math.radians(lon - LON) * math.cos(math.radians(LAT))
    y = 6371 * math.radians(lat - LAT)
    return [round(x, 6), round(y, 6)]


def bearing(event):
    lat, lon = geography(event)
    a, b, dl = map(math.radians, (lat, LAT, lon - LON))
    east = math.cos(a) * math.sin(dl)
    north = math.cos(b) * math.sin(a) - math.sin(b) * math.cos(a) * math.cos(dl)
    return round(math.degrees(math.atan2(east, north)) % 360, 6)


def reference():
    # No waveform, correlation, phase pick or fit enters any reference.
    sites = RECORDS["stations"]
    controls = RECORDS["control_sites"]
    return {
        "ties": [list(sites).index(s) + 1 for s in controls],
        "locations": [coordinate(sites[s]) for s in sites if s not in controls],
        "bearings": [bearing(e) for e in RECORDS["events"].values()],
    }


def panels(record, path):
    t0 = obspy.UTCDateTime(parse_qs(urlparse(record["url"]).query)["starttime"][0])
    stream = obspy.read(str(path), format="MSEED")
    stream.merge(method=0)
    image = Image.new("L", (WIDTH, STRIP * len(RECORDS["stations"])), 255)
    draw = ImageDraw.Draw(image)
    for x in range(0, WIDTH, 100):
        draw.line((x, 0, x, image.height - 1), fill=222)
    for i, (name, site) in enumerate(RECORDS["stations"].items()):
        y = i * STRIP + STRIP // 2
        draw.line((0, y, WIDTH - 1, y), fill=205)
        traces = stream.select(network="NC", station=name, location=site["location"], channel="HHZ")
        if not traces:
            continue
        (tr,) = traces
        if (np.ma.is_masked(tr.data) or tr.stats.starttime - t0 > 1
                or t0 + 175 - tr.stats.endtime > 1):
            continue
        assert tr.stats.sampling_rate == 100
        tr.detrend("linear").taper(0.05)
        tr.filter("bandpass", freqmin=0.045, freqmax=1.8, corners=4, zerophase=True)
        samples = np.interp(15 + np.arange(WIDTH) / 20, tr.times(reftime=t0), tr.data)
        scale = np.percentile(abs(samples), 99)
        offsets = np.rint(np.clip(samples * 38 / scale, -46, 46)).astype(int)
        draw.line(list(enumerate((y - offsets).tolist())), fill=0)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify-catalogues", action="store_true")
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    if args.verify_catalogues:
        verify_catalogues(args.cache)
    assets = args.output / "environment/assets"
    tests = args.output / "tests"
    assets.mkdir(parents=True, exist_ok=True)
    tests.mkdir(parents=True, exist_ok=True)
    (tests / "gt.json").write_text(json.dumps(reference(), indent=2) + "\n")
    print("Control sites:", [coordinate(RECORDS["stations"][s]) for s in RECORDS["control_sites"]])
    for i, (key, event) in enumerate(RECORDS["events"].items(), 1):
        assert event["locationSource"] == "us"
        path = assets / f"panel{i:02d}.png"
        image = panels(event, source(key + ".ms", event, args.cache))
        image.save(path)
        print(path.name, hashlib.sha256(image.tobytes()).hexdigest())


if __name__ == "__main__":
    main()
