"""Reconcile source measurements with the task. See README for the input path."""
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
src = json.loads((here/"source.json").read_text(encoding="utf-8"))
assets = here.parent/"environment"/"assets"
recorded = json.loads((here.parent/"tests"/"gt.json").read_text(encoding="utf-8"))
raw = Path(sys.argv[1])
cv.setNumThreads(1)


def sha(path):
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for part in iter(lambda: handle.read(1048576), b""):
            digest.update(part)
        return digest.hexdigest()


import io
import re
import zipfile


def check():
    for name, digest in src["data"].items():
        assert sha(raw/name) == digest
    person = int(re.fullmatch(r"full(\d+)_use",src["source_id"])[1])
    truth = {}
    with zipfile.ZipFile(raw/"grasps.zip") as grasps, zipfile.ZipFile(raw/"contact_maps.zip") as maps:
        for obj,meta in src["items"].items():
            idx = meta["candidate_order"].index(person)
            tag = "object_"+obj
            set_id = f"S{idx+1:02d}"
            assert truth.setdefault("set",set_id) == set_id
            # Verify the object origin from the measured surface rather than the fit.
            surface = maps.read(f"full{person}_use/{obj}/{obj}.ply")
            header, content = surface.split(b"end_header\n",1)
            n = int(re.search(rb"element vertex (\d+)",header)[1])
            arr = np.frombuffer(content,dtype=[("p","<f8",(6,)),("c","u1",(3,))],count=n)
            center = (arr["p"][:,:3]*1000).mean(0)
            assert np.max(abs(center-meta["origin_mm"])) < 1e-7
            poses = json.loads((assets/tag/"hands.json").read_text(encoding="utf-8"))
            for j,p in enumerate(meta["candidate_order"]):
                data = grasps.read(f"grasps/full{p}_use/{obj}.zip")
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    hands = json.loads(archive.read(obj+"/annotations.json"))["hands"]
                assert [bool(item["valid"]) for item in hands] == [False,True]
                assert max(hands[1]["avg_reprojection_errors"]) <= 10
                u = np.array(hands[1]["joints"])*1000
                local = np.array(poses[f"S{j+1:02d}"])
                dist = lambda a: np.linalg.norm(a[:,None,:]-a[None,:,:],axis=2)
                assert abs(dist(u)-dist(local)).max() < .002
                if p == person:
                    truth[tag] = (u[4::4]-center).round(6).tolist()
    assert truth==recorded
    print("33 sets of four hand shapes and 20 measured fingertip centers agree.")


if __name__ == "__main__":
    check()
