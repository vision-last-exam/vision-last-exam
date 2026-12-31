"""Export untouched DZT samples. Read the solution from the original layout."""
import hashlib
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image


def rebuild(archive, assets):
    assert hashlib.md5(archive.read_bytes()).hexdigest() == "b8d45fbbb80423b83cd71dc7d36a60ad"
    grid = np.r_[0:151:15, 210:361:15]
    positions = np.random.default_rng(14783997).permutation(grid)
    members = {f"Y{i:02d}.png": f"Grid_AlongX_Y{y:03d}.DZT"
               for i, y in enumerate(positions, 1)}
    members.update({f"R{r:03d}.png": f"Circle_R{r:03d}.DZT" for r in range(30, 181, 15)})
    assets.mkdir(parents=True, exist_ok=True)
    records = {}
    with ZipFile(archive) as source:
        assert source.testzip() is None
        for name, member in members.items():
            data = source.read("scanning dataset/" + member)
            header = struct.unpack_from("<5H5fH", data)
            assert header[1:4] == (1024, 512, 16)
            straight = name.startswith("Y")
            assert header[9] == (17 if straight else 16)
            traces = np.frombuffer(data, "<u2", offset=1024).reshape(-1, 512)
            pixels = traces[:740 if straight else None, 2:].T.copy()
            file = assets / name
            if not file.exists():
                Image.fromarray(pixels).save(file)
            with Image.open(file) as im:
                assert not im.info and np.array_equal(pixels, np.asarray(im))
            records[name] = dict(member=member, traces=len(traces), width=pixels.shape[1],
                                 header=header, raw_sha256=hashlib.sha256(data).hexdigest(),
                                 sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    assert min(r["traces"] for n, r in records.items() if n.startswith("Y")) == 740
    target, = [int(n[1:3]) for n, m in members.items()
               if m == f"Grid_AlongX_Y{180 + 105:03d}.DZT"]
    return {"line": target}, records


if __name__ == "__main__":
    gt, source_records = rebuild(*map(Path, sys.argv[1:]))
    print(json.dumps(dict(gt=gt, records=source_records), indent=2))
