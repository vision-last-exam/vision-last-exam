"""Audit PNG structure and probe the actual verifier at and beyond the boundary."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import grade

prov = json.loads((ROOT / "authoring/provenance.json").read_text())
assets = ROOT / "environment/assets"
assert sorted(p.name for p in assets.iterdir()) == [f"z_{i:02}.png" for i in range(32)]
total = 0
for p in assets.iterdir():
    raw = p.read_bytes()
    total += len(raw)
    assert hashlib.sha256(raw).hexdigest() == prov["outputs"][p.name]["sha256"]
    assert raw[:8] == b"\x89PNG\r\n\x1a\n" and raw[24:26] == b"\x10\x00"
    i = 8
    chunks = []
    while i < len(raw):
        chunks.append(raw[i+4:i+8])
        i += 12 + struct.unpack(">I", raw[i:i+4])[0]
    assert i == len(raw) and chunks[0] == b"IHDR" and chunks[-1] == b"IEND"
    assert set(chunks) == {b"IHDR", b"IDAT", b"IEND"}
    with Image.open(p) as im:
        assert im.size == (384,384)
        im.verify()
assert total <= 20 * 2**20
a, b, c = json.loads((ROOT / "tests/expected.json").read_text())["nodule_xyz"]
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "answer.json"
    assert grade(path) == 0
    def test(xyz, ok):
        path.write_text(json.dumps({"nodule_xyz":xyz}))
        assert grade(path) == ok
    for v in [None, [], [a,b], [a,b,c,0], [float(a),b,c], [str(a),b,c], [a,b,True],
              [a,b,None], [a,b,32], [a,b,-1], [384,b,c], [a,384,c], [-1,b,c]]:
        test(v,0)
    for dx,dy,dz in [(0,0,0),(8,0,2),(-8,0,-2),(0,8,2),(0,-8,0),(5,6,-1)]:
        test([a+dx,b+dy,c+dz],1)
    for dx,dy,dz in [(8,1,0),(0,0,-3),(0,0,3),(-9,0,0),(6,6,0)]:
        test([a+dx,b+dy,c+dz],0)
    valid = json.dumps([a,b,c])
    for token in ["null","NaN","Infinity","-Infinity",valid]:
        for key in ["nodule_xyz"," nodule_xyz","nodule_xyz ","extra"]:
            path.write_text('{"'+key+'":'+token+',"nodule_xyz":'+valid+'}')
            assert grade(path)==0
    for raw in (b"",b"{",b"null",b"\xff",b"[]" ,b"["*3000+b"]"*3000):
        path.write_bytes(raw)
        assert grade(path)==0
hits = sum(x*x+y*y <= 64 for x in range(-8,9) for y in range(-8,9))*5
assert 8<=a<376 and 8<=b<376 and 2<=c<30
print(f"{total} PNG bytes. Checks passed. Uniform guess {hits}/{384*384*32} = {hits/(384*384*32):.6%}")
