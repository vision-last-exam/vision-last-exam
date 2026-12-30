#!/usr/bin/env python3
"""Reference positions and images from the public sources listed in survey.csv.

photo, aerial         names in the task; the last twelve rows have no photograph
point                 LUCAS point; empty for ten places picked near the stations
latitude, longitude   where the surveyor stood: GPS record, LUCAS 2018 micro data
view                  compass direction of the photograph (N, E, S or W)
easting, northing     the same position in ETRS89 / UTM
up_azimuth, x, y      random turn of the aerial image and random pixel of that position

heading = azimuth of the view - up_azimuth. Rebuilding the images needs numpy and opencv.

  python3 build_assets.py [--check ../tests/gt.json] [--fetch FOLDER]
"""
import argparse
import csv
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO = "https://gisco-services.ec.europa.eu/lucas/photos/2018/ES/{}/{}/{}{}.jpg"
ORTHO = ("https://www.ign.es/wms-inspire/pnoa-ma?service=WMS&version=1.3.0&request=GetMap&layers=OI.OrthoimageCoverage"
         "&styles=&crs=EPSG:258{}&bbox={:.2f},{:.2f},{:.2f},{:.2f}&width=2400&height=2400&format=image/png")
AZIMUTH = {"N": 0, "E": 90, "S": 180, "W": 270}
HALF, SIZE, METRE = 600, 2000, 4  # metres around the station, pixels of the image, pixels per metre


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": "python-client"})
    with urllib.request.urlopen(request, timeout=90) as reply:
        return reply.read()


def soften(image, seed):
    """Suppress the source grid. Shifts per axis have a standard deviation of 1.5 px for the image and 6 px for colour."""
    import cv2
    import numpy as np

    rng = np.random.default_rng(seed)

    def blur(field, sigma):
        return cv2.GaussianBlur(field, (0, 0), sigma, borderType=cv2.BORDER_REFLECT)

    def shift(size, sigma):
        field = blur(rng.standard_normal((SIZE // 4, SIZE // 4)).astype(np.float32), sigma / 4)
        return cv2.resize(field * (size / field.std()), (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)

    def grain(size):
        return size * blur(rng.standard_normal((SIZE, SIZE)).astype(np.float32), 0.6)

    v, u = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    image = blur(image.astype(np.float32), 0.7)
    image = cv2.remap(image, u + shift(1.5, 40), v + shift(1.5, 40), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    blue, green, red = cv2.split(image)
    luma = 0.114 * blue + 0.587 * green + 0.299 * red
    mean = blur(luma, 8)
    spread = blur(luma * luma, 8) - mean * mean + 6
    u, v = u + shift(6, 25), v + shift(6, 25)
    colours = []
    for colour in (blue - luma, red - luma):
        colour = cv2.remap(blur(colour, 2.5), u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        level = blur(colour, 8)
        slope = (blur(colour * luma, 8) - mean * level) / spread
        colours.append(blur(slope, 8) * luma + blur(level - slope * mean, 8))
    luma += grain(3.3)
    blue, red = (luma + colour + grain(1.6) for colour in colours)
    green = (luma - 0.114 * blue - 0.299 * red) / 0.587
    return np.clip(cv2.merge([blue, green, red]), 0, 255).astype(np.uint8)


def build(row, folder):
    import cv2
    import numpy as np

    def image(url):
        return cv2.imdecode(np.frombuffer(download(url), np.uint8), cv2.IMREAD_COLOR)

    point, east, north = row["point"], float(row["easting"]), float(row["northing"])
    tiles = [[image(ORTHO.format(row["utm_zone"], e, n, e + HALF, n + HALF)) for e in (east - HALF, east)] for n in (north, north - HALF)]
    ortho = np.vstack([np.hstack(line) for line in tiles])
    turn, centre = np.radians(float(row["up_azimuth"])), HALF * METRE - 0.5
    u, v = np.meshgrid(np.arange(SIZE, dtype=np.float32), np.arange(SIZE, dtype=np.float32))
    right, up = u - float(row["x"]), float(row["y"]) - v
    e, n = right * np.cos(turn) + up * np.sin(turn), up * np.cos(turn) - right * np.sin(turn)
    aerial = cv2.remap(ortho, (centre + e).astype(np.float32), (centre - n).astype(np.float32), cv2.INTER_LANCZOS4)
    if row["photo"]:
        photo = image(PHOTO.format(point[:3], point[3:6], point, row["view"]))[:1120]
        cv2.imwrite(os.path.join(folder, row["photo"] + ".jpg"), photo, [cv2.IMWRITE_JPEG_QUALITY, 93])
    aerial = soften(aerial, int(row["aerial"][1:]))
    cv2.imwrite(os.path.join(folder, row["aerial"] + ".jpg"), aerial, [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check")
    ap.add_argument("--fetch")
    args = ap.parse_args()
    with open(os.path.join(HERE, "survey.csv"), newline="") as fh:
        rows = list(csv.DictReader(fh))
    aerials, photos = sorted(r["aerial"] for r in rows), sorted(r["photo"] for r in rows if r["photo"])
    if aerials != [f"A{i:02d}" for i in range(1, 21)] or photos != [f"P{i:02d}" for i in range(1, 9)]:
        sys.exit("Names are missing or repeated in survey.csv")
    truth = None
    if args.check:
        with open(args.check) as fh:
            truth = json.load(fh)["photos"]
        if photos != sorted(truth):
            sys.exit("Photo names differ between survey.csv and the answer key")
    wrong = 0
    for row in rows:
        if row["photo"]:
            heading = round((AZIMUTH[row["view"]] - float(row["up_azimuth"])) % 360, 1)
            found = {"aerial": row["aerial"], "x": float(row["x"]), "y": float(row["y"]), "heading": heading}
            same = truth is None or found == truth[row["photo"]]
            wrong += not same
            print(row["photo"], found, "" if truth is None else "same as gt.json" if same else "DIFFERS", flush=True)
        if args.fetch:
            os.makedirs(args.fetch, exist_ok=True)
            build(row, args.fetch)
    if wrong:
        sys.exit(f"{wrong} photographs differ from {args.check}")


if __name__ == "__main__":
    main()
