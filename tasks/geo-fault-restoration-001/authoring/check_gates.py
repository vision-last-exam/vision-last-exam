"""Run with python -B. Exercise the verifier via files in temporary directories."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import tomllib

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
assets = ROOT / 'environment/assets'
prov = json.loads((ROOT/'authoring/provenance.json').read_text(encoding='utf8'))
assert not prov['is_synthetic']
assert set(p.name for p in assets.iterdir()) == set(prov['asset_sha256'])
size = 0
for filename, digest in prov['asset_sha256'].items():
    raw = (assets/filename).read_bytes()
    size += len(raw)
    assert hashlib.sha256(raw).hexdigest() == digest
    assert raw[24] == (16 if filename == 'dem.png' else 8) and raw[25] == 0
    offset = 8
    chunks = []
    while offset < len(raw):
        n, kind = struct.unpack_from('>I4s', raw, offset)
        chunks.append(kind)
        offset += n + 12
    assert offset == len(raw) and chunks[0] == b'IHDR' and chunks[-1] == b'IEND'
    assert set(chunks[1:-1]) == {b'IDAT'}
    with Image.open(assets/filename) as im:
        assert im.size == (2048,2048) and not im.info
        im.verify()
assert size <= 28*1024**2
print(size, 'asset bytes, grayscale, only IHDR/IDAT/IEND')
assert tomllib.loads((ROOT/'task.toml').read_text())['metadata']['domain'] == 'D05 Civil & Earth Sciences'
assert (ROOT/'environment/Dockerfile').read_bytes().endswith(b'CMD ["sleep", "infinity"]\n')
for name in ['environment/Dockerfile','solution/solve.sh','tests/test.sh']:
    assert b'\r' not in (ROOT/name).read_bytes()
good = (ROOT/'tests/expected.json').read_text().strip()
truth = json.loads(good)
x,y = truth['downstream_channel_xy']
bad = [None,b'','   ',b'\xff','{','null','[]','{}','false',good+'{}',
       good.replace('right_lateral','left_lateral'),
       good[:-1]+',"extra":1}',good[:-1]+'," slip_sense":"right_lateral"}',
       good[:-1]+',"slip_sense":"right_lateral"}',
       good[:-1]+',"slip_sense":"left_lateral","slip_sense":"right_lateral"}',
       good.replace('"right_lateral"','null'), '{"slip_sense":"right_lateral"}',
       '{"downstream_channel_xy":['+str(x)+','+str(y)+']}']
bad += [good.replace(str(x), t) for t in ['NaN','Infinity','-Infinity','null','true',
                                        '"1071"','1071.0','1.071e3','-1','2048', '1e9999']]
bad += [json.dumps(dict(truth, downstream_channel_xy=t))
        for t in [None, False, x, [x], [x,y,0], {"0":x,"1":y}, [y,x]]]
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    def test(value, expected):
        if value is not None:
            (folder/'answer.json').write_bytes(value if isinstance(value, bytes) else value.encode())
        subprocess.run([sys.executable, '-B', str(ROOT/'tests/evaluate.py')],
                       env=dict(os.environ,VLE_WORKSPACE_DIR=tmp,VLE_LOG_DIR=tmp),
                       check=True, capture_output=True, timeout=10)
        assert float((folder/'reward.txt').read_text()) == expected, value
        assert json.loads((folder/'report.json').read_text())['reward'] == expected
    for val in bad:
        test(val, 0)
    for dx,dy in [(0,0),(18,0),(-18,0),(0,18),(0,-18),(12,13),(18,1),(0,19),(13,13)]:
        test(json.dumps(dict(truth, downstream_channel_xy=[x+dx,y+dy])), int(dx*dx+dy*dy<=324))
print(len(bad), 'negative probes and 9 distance probes passed')
