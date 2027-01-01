"""Rebuild using python build.py /path/to/raw. See provenance.json for source URLs.
Requires numpy, scipy, pydicom and Pillow. Put the XML ZIP at RAW/XML.zip and
the original IDC DICOM objects at RAW/<four-digit-case>/*.dcm.
"""
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np
import pydicom
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial.distance import pdist

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(sys.argv[1])
CASE, UUID, MEMBER = "0850", "3dfe71a5-af29-4138-bcf9-fa16bb0947b9", "tcia-lidc-xml/188/255.xml"
X, Y, START, N = 41, 54, 118, 32
W = 384
ASSETS = ROOT / "environment/assets"
XML_URL = "https://www.cancerimagingarchive.net/wp-content/uploads/LIDC-XML-only.zip"
BASE = f"https://idc-open-data.s3.amazonaws.com/{UUID}/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    (ROOT / path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def depth(ds):
    return float(ds.ImagePositionPatient[2])


archive = RAW / "XML.zip"
with ZipFile(archive) as zf:
    xml = zf.read(MEMBER)
root = ET.fromstring(xml)
for tag in root.iter():
    tag.tag = tag.tag.split("}")[-1]
series = root.findtext(".//SeriesInstanceUid")
files = sorted((RAW / CASE).glob("*.dcm"),
               key=lambda f: depth(pydicom.dcmread(f, stop_before_pixels=True)))
headers = [pydicom.dcmread(f, stop_before_pixels=True) for f in files]
assert all(d.SeriesInstanceUID == series and d.PatientID == "LIDC-IDRI-" + CASE
           and d.Modality == "CT" for d in headers)
zmm = np.array(list(map(depth, headers)))
spacing = float(headers[0].PixelSpacing[0])
step = float(np.median(np.diff(zmm)))
assert np.allclose(np.diff(zmm), step) and step > 0
lookup = {d.SOPInstanceUID: i for i, d in enumerate(headers)}
assert len(lookup) == len(files)
sessions = root.findall("readingSession")
assert len(sessions) == 4
votes = np.zeros((N, W, W), dtype=np.uint8)
catalog = []
for index, session in enumerate(sessions, 1):
    hits = 0
    for node in session.findall("unblindedReadNodule") + session.findall("nonNodule"):
        rois = node.findall("roi") or [node]
        mark = dict(session=index, category=node.tag, id=node[0].text, source_indices=[])
        mask = np.zeros_like(votes)
        for roi in rois:
            i = lookup[roi.findtext("imageSOP_UID").strip()]
            assert abs(float(roi.findtext("imageZposition")) - zmm[i]) < 0.001
            mark["source_indices"].append(i)
            if not START <= i < START + N:
                continue
            pts = [(X + W - 1 - int(p.findtext("xCoord")),
                    Y + W - 1 - int(p.findtext("yCoord")))
                   for p in roi.findall("edgeMap") + roi.findall("locus")]
            assert pts
            if len(pts) == 1:
                mark["point"] = [*pts[0], i - START]
            assert roi.findtext("inclusion", "TRUE").strip().upper() == "TRUE"
            img = Image.new("L", (W, W))
            pen = ImageDraw.Draw(img)
            if len(pts) == 1:
                pen.point(pts[0], 1)
            else:
                # LIDC contour pixels lie outside the lesion.
                pen.polygon(pts, fill=1, outline=0)
            mask[i - START] |= np.asarray(img)
        mark["in_crop"] = bool(mask.any())
        if mark["in_crop"] and node.tag == "unblindedReadNodule":
            hits += 1
            assert node.find("characteristics") is not None
            mark.update(texture=int(node.findtext("characteristics/texture")),
                        subtlety=int(node.findtext("characteristics/subtlety")),
                        center_xyz=np.argwhere(mask).mean(0)[::-1].round(3).tolist())
            votes += mask
        catalog.append(mark)
    assert hits == 1

majority = votes >= 3
assert ndimage.label(majority, np.ones((3, 3, 3)))[1] == 1
center = np.argwhere(majority).mean(0)
k, y, x = np.rint(center).astype(int).tolist()
# Maximum distance between included voxel centers on one axial section.
diameter = max(pdist(np.argwhere(plane)).max() * spacing for plane in majority
               if plane.sum() > 1)
assert 5 <= diameter <= 9
assert np.max(np.linalg.norm(np.argwhere(majority)[:, 1:] - [y, x], axis=1)) <= 8
assert np.max(abs(np.argwhere(majority)[:, 0] - k)) <= 2
assert votes[k, y, x] == 4
assert all(np.linalg.norm(np.array(m["center_xyz"][:2]) - [x, y]) <= 8 and
           abs(m["center_xyz"][2] - k) <= 2 for m in catalog if "center_xyz" in m)
save("tests/expected.json", dict(nodule_xyz=[x, y, k]))
hashes = {"XML.zip": sha(archive.read_bytes()), MEMBER: sha(xml)}
outputs = {}
for j, f in enumerate(files[START:START + N]):
    d = pydicom.dcmread(f)
    assert d.Rows == d.Columns == 512 and d.RescaleSlope == 1 and d.RescaleIntercept == -1024
    assert list(d.ImageOrientationPatient) == [-1, 0, 0, 0, -1, 0]
    assert list(d.PixelSpacing) == [spacing, spacing]
    assert d.ImagePositionPatient[:2] == headers[START].ImagePositionPatient[:2]
    assert getattr(d, "BurnedInAnnotation", "NO") == "NO"
    hu = d.pixel_array.astype(float) * float(d.RescaleSlope) + float(d.RescaleIntercept)
    cropped = np.rot90(hu[Y:Y+W, X:X+W], 2)
    assert cropped.shape == (W, W) and np.equal(cropped, np.rint(cropped)).all()
    assert cropped.min() >= -32768 and cropped.max() <= 32767
    path = ASSETS / f"z_{j:02}.png"
    Image.fromarray((cropped + 32768).astype(np.uint16)).save(path)
    assert np.array_equal(np.asarray(Image.open(path), dtype=np.int32) - 32768, cropped)
    hashes[f.name] = sha(f.read_bytes())
    outputs[path.name] = dict(input=f.name, sha256=sha(path.read_bytes()))
assert len(outputs) == N and sum(p.stat().st_size for p in ASSETS.iterdir()) <= 20 * 2**20
save("authoring/provenance.json", dict(
    is_synthetic=False, case="LIDC-IDRI-" + CASE, license="CC-BY-3.0",
    upstream_sources=["https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX", XML_URL, BASE,
                      f"https://idc-open-data.s3.amazonaws.com/?list-type=2&prefix={UUID}/"],
    ground_truth_citation="Armato et al., Medical Physics (2011), doi:10.1118/1.3528204. "
                          "TCIA LIDC-IDRI final XML reading sessions, " + MEMBER,
    series_count=len(files), spacing_xyz_mm=[spacing, spacing, step],
    transform="Sort by increasing ImagePositionPatient[2], zero-based. "
              f"Read [{START}:{START+N}, {Y}:{Y+W}, {X}:{X+W}] in z,y,x. "
              "Apply DICOM slope and intercept exactly, rotate 180 degrees in plane, "
              "store HU+32768 as unsigned 16-bit grayscale PNG without metadata.",
    majority_axial_span_mm=float(diameter),
    consensus_rule="Rasterize interiors excluding contour pixels. Use >=3 votes. "
                   "Centroid in voxel indices rounded to nearest integer on each axis.",
    marks=catalog, agreement_counts={i:int((votes == i).sum()) for i in range(1,5)},
    centroid_xyz=center[::-1].tolist(), raw_sha256=hashes, outputs=outputs))
print(x, y, k, spacing, step, [m for m in catalog if m["in_crop"]])
