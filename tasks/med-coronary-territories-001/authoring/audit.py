"""Cross-check the task against the original archives or matching extracted directories."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import cv2 as cv
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"


class Source:
    def __init__(self, path):
        self.path = path
        self.zip = ZipFile(path) if path.is_file() else None
        self.hashes = {}

    def read(self, name):
        raw = self.zip.read(name) if self.zip else (self.path / name).read_bytes()
        self.hashes[name] = sha256(raw).hexdigest()
        return raw

    def image(self, name):
        im = cv.imdecode(np.frombuffer(self.read(name), np.uint8), cv.IMREAD_UNCHANGED)
        assert im.dtype == np.uint8 and im.shape == (512, 512)
        return im


def check_png(key, img, write):
    path = ASSETS / "images" / f"{key}.png"
    if write:
        assert cv.imwrite(str(path), img, [cv.IMWRITE_PNG_COMPRESSION, 9])
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    off = 8
    chunks = []
    while off < len(raw):
        chunks.append(raw[off + 4 : off + 8])
        off += 12 + int.from_bytes(raw[off : off + 4], "big")
    assert off == len(raw) and chunks[0] == b"IHDR" and chunks[-1] == b"IEND"
    assert set(chunks[1:-1]) == {b"IDAT"}
    with Image.open(BytesIO(raw)) as im:
        assert im.mode == "L" and not im.info and not im.getexif()
        assert np.array_equal(np.asarray(im), img)
    return sha256(raw).hexdigest()


def segments(arcade, selection, query, gt, write):
    data = json.loads(arcade.read("arcade/syntax/test/annotations/test.json"))
    cats = {a["id"]: str(a["name"]) for a in data["categories"]}
    summary = {}
    for k, points in query.items():
        file = selection[k]["syntax_test_file"]
        im = arcade.image("arcade/syntax/test/images/" + file)
        digest = check_png(k, im, write)
        (idx,) = [a["id"] for a in data["images"] if a["file_name"] == file]
        masks = []
        for ann in data["annotations"]:
            if ann["image_id"] != idx:
                continue
            contours = [
                np.asarray(p, np.float32).reshape(-1, 2) for p in ann["segmentation"]
            ]
            mask = cv.fillPoly(
                np.zeros_like(im), [p.round().astype(np.int32) for p in contours], 1
            )
            masks.append((ann["id"], cats[ann["category_id"]], mask, contours))
        all_mask = np.sum([m[2] for m in masks], axis=0)
        signal = im.astype(np.float32)
        contrast = cv.GaussianBlur(signal, (0, 0), 8) - cv.GaussianBlur(
            signal, (0, 0), 1.55
        )
        rows = []
        assert len(points) == len(set(gt[k])) == 5
        for (x, y), expected in zip(points, gt[k], strict=True):
            ((aid, code, own, poly),) = [m for m in masks if m[2][y, x]]
            assert code == expected
            assert [
                m[0]
                for m in masks
                if any(cv.pointPolygonTest(p, (x, y), False) >= 0 for p in m[3])
            ] == [aid]
            inside = float(cv.distanceTransform(own, cv.DIST_L2, 0)[y, x])
            outside = float(
                cv.distanceTransform((all_mask == own).astype(np.uint8), cv.DIST_L2, 0)[
                    y, x
                ]
            )
            depth = max(cv.pointPolygonTest(p, (x, y), True) for p in poly)
            diff = float(contrast[y, x])
            assert depth >= 4.5 and outside >= 20 and diff >= 9
            rows.append(
                {
                    "point": [x, y],
                    "code": code,
                    "annotation_id": aid,
                    "polygon_edge_px": round(depth, 3),
                    "nearest_background_px": round(inside, 3),
                    "nearest_other_px": round(outside, 3),
                    "contrast": round(diff, 3),
                }
            )
        summary[k] = {"image_id": idx, "png_sha256": digest, "queries": rows}
    return summary


def lesions(cad, selection, gt, write):
    cohort = set()
    rows = {}
    for key, entry in selection.items():
        if not key.startswith("L"):
            continue
        names = [entry["frame"], *entry["support"]]
        assert len(names) == len(set(names)) == 3
        patient, video, _ = names[0].split("_")
        assert patient not in cohort
        cohort.add(patient)
        base = f"CADICA/selectedVideos/{patient}/"
        prefix = base + video + "/"
        positive = video in cad.read(base + "lesionVideos.txt").decode().split()
        control = video in cad.read(base + "nonlesionVideos.txt").decode().split()
        assert positive != control
        assert control == (gt[key] is None)
        selected = (
            cad.read(prefix + f"{patient}_{video}_selectedFrames.txt").decode().split()
        )
        assert set(names) <= set(selected)
        if control:
            folder = prefix + "groundtruth/"
            if cad.zip:
                assert not any(
                    f.startswith(folder) and f.endswith(".txt")
                    for f in cad.zip.namelist()
                )
            else:
                assert not list((cad.path / folder).glob("*.txt"))
        frames = []
        readings = []
        for name in names:
            assert name.split("_")[:2] == [patient, video]
            frames.append(cad.image(prefix + "input/" + name + ".png"))
            if control:
                readings.append({"source": name, "box_xywh": None, "category": None})
                continue
            annot = cad.read(prefix + "groundtruth/" + name + ".txt").split()
            assert len(annot) == 5
            severity = annot[4].decode()
            assert severity in {"p50_70", "p70_90", "p90_98"}
            x, y, w, h = box = list(map(int, annot[:4]))
            assert 0 <= x < x + w < 512 and 0 <= y < y + h < 512
            assert max(w, h) <= 65
            readings.append({"source": name, "box_xywh": box, "category": severity})
        assert readings[0]["box_xywh"] == gt[key]
        assert len({sha256(a.tobytes()).digest() for a in frames}) == 3
        digest = check_png(key, np.hstack(frames), write)
        rows[key] = {
            "png_sha256": digest,
            "run_list": "lesionVideos.txt" if positive else "nonlesionVideos.txt",
            "frames": readings,
        }
        if control:
            continue
        x, y, w, h = gt[key]
        assert min(w, h) >= 16
        # Integer lattice in the box dilated by a closed Euclidean disk of radius 3.
        yy, xx = np.ogrid[:512, :512]
        dist2 = (
            np.maximum(0, np.maximum(x - xx, xx - x - w)) ** 2
            + np.maximum(0, np.maximum(y - yy, yy - y - h)) ** 2
        )
        rows[key]["accepted_points"] = int(np.sum(dist2 <= 9))
        rows[key]["center_clearance_px"] = min(w, h) // 2
    assert len(cohort) == 24
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arcade", type=Path)
    parser.add_argument("cadica", type=Path)
    parser.add_argument("--rebuild-images", action="store_true")
    args = parser.parse_args()
    selection = json.loads((ROOT / "authoring/selection.json").read_text())
    query = json.loads((ASSETS / "queries.json").read_text())
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    assert (
        set(selection)
        == set(gt)
        == {p + f"{i:02}" for p, n in [("A", 16), ("L", 24)] for i in range(1, n + 1)}
    )
    assert set(query) == {k for k in selection if k.startswith("A")}
    ar, ca = Source(args.arcade), Source(args.cadica)
    a = segments(ar, selection, query, gt, args.rebuild_images)
    l = lesions(ca, selection, gt, args.rebuild_images)
    assert len({v["png_sha256"] for v in [*a.values(), *l.values()]}) == 40
    files = {
        p.relative_to(ASSETS).as_posix(): p.stat().st_size
        for p in ASSETS.rglob("*")
        if p.is_file()
    }
    assert set(files) == {"queries.json"} | {f"images/{k}.png" for k in selection}
    total = sum(files.values())
    assert total < 18 * 1024**2
    qs = [q for row in a.values() for q in row["queries"]]
    positive = [r for r in l.values() if r["run_list"] == "lesionVideos.txt"]
    control_count = len(l) - len(positive)
    counts = Counter(r["frames"][0]["category"] for r in positive)
    assert 6 <= control_count <= 8 and counts["p90_98"] <= 4
    assert len(qs) == 80 and len({r["image_id"] for r in a.values()}) == 16
    summary = {
        "public_bytes": total,
        "png_count": len(a) + len(l),
        "native_frames": len(a) + 3 * len(l),
        "syntax_queries": len(qs),
        "unique_polygon_hits": len(qs),
        "syntax_codes": len({r["code"] for r in qs}),
        "minima": {
            k: min(r[k] for r in qs)
            for k in (
                "polygon_edge_px",
                "nearest_background_px",
                "nearest_other_px",
                "contrast",
            )
        },
        "distinct_cadica_patients": len(l),
        "positive_runs": len(positive),
        "nonlesion_runs": control_count,
        "single_box_frames_checked": 3 * len(positive),
        "nonlesion_frames_checked": 3 * control_count,
        "primary_categories": dict(counts),
        "max_box_side_all_frames_px": max(
            max(f["box_xywh"][2:]) for r in positive for f in r["frames"]
        ),
        "min_center_clearance_px": min(r["center_clearance_px"] for r in positive),
        "max_accepted_fraction": round(
            max(r["accepted_points"] for r in positive) / 512**2, 7
        ),
    }
    print(
        json.dumps(
            {
                "summary": summary,
                "segments": a,
                "localizations": l,
                "source_members_sha256": {**ar.hashes, **ca.hashes},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
