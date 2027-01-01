"""Check repeat photographs geometrically. Uses OpenCV for author review only."""

from pathlib import Path
import zipfile
import sys
import cv2
import numpy as np

cv2.setNumThreads(1)
book = zipfile.ZipFile(next(Path(sys.argv[1]).glob("*UnicodeAnnotations.zip")))
import json

files = json.loads((Path(__file__).parent / "repeats.json").read_text())
pairs = [
    (
        a.replace("page/", "").replace(".xml", ".jpg"),
        b.replace("page/", "").replace(".xml", ".jpg"),
    )
    for a, b, _ in files
]
assert len(pairs) == 10
sift = cv2.SIFT_create(nfeatures=1700)


def features(n):
    im = cv2.imdecode(np.frombuffer(book.read(n), dtype="uint8"), 0)
    k, d = sift.detectAndCompute(im, None)
    return np.float32([v.pt for v in k]), d


for a, b in pairs:
    x, u = features(a)
    y, v = features(b)
    edges = cv2.BFMatcher().knnMatch(u, v, k=2)
    keep = [p for p, q in edges if p.distance < 0.69 * q.distance]
    left = x[[p.queryIdx for p in keep]]
    right = y[[p.trainIdx for p in keep]]
    h, mask = cv2.findHomography(left, right, cv2.RANSAC, 6.0)
    width = np.ptp(left[mask.ravel() > 0, 0])
    print(a[-10:-4], b[-10:-4], len(keep), mask.sum(), int(width), flush=True)
