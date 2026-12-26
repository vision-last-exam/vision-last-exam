#!/usr/bin/env python3
"""Offline labeled-source audit and lossless shipped-image integrity replay."""
import numpy as np,json,hashlib,binascii,zipfile,sys,io
from pathlib import Path
from PIL import Image
from scipy.ndimage import distance_transform_edt
root=Path(sys.argv[1]); manifest=json.loads(Path(__file__).with_name('source_manifest.json').read_text())
encoding=json.loads(Path(__file__).with_name('encoding_manifest.json').read_text())
points=(root/'field_points.json').read_bytes()
assert hashlib.sha256(points).hexdigest()==encoding['point_spec_sha256']
G=json.loads(points); labels={n:int(i) for i,n in manifest['classes'].items()}
gt=json.loads((Path(__file__).parent.parent/'tests/gt.json').read_text())
refs={x['field']:x for x in manifest['fields']}
orders=['ppl.jpg','xpl_000.jpg','xpl_015.jpg','xpl_030.jpg','xpl_045.jpg','xpl_060.jpg','xpl_075.jpg','xpl_090.jpg']
n=0; mine=1e20
with zipfile.ZipFile(Path(__file__).with_name('source_masks.zip')) as z:
    for field in G['fields']:
        code=field['field']; trace=refs[code]
        for f in trace['images']:
            d=(root/code/Path(f['asset']).name).read_bytes()
            e=encoding['images'][f['asset'].removeprefix('assets/')]
            assert e['original_sha256']==f['sha256'] and e['original_zip_crc32']==f['zip_crc32_hex']
            assert len(d)==e['optimized_bytes'] and hashlib.sha256(d).hexdigest()==e['optimized_sha256']
            with Image.open(io.BytesIO(d)) as im:
                assert list(im.size)==e['dimensions'] and im.mode==e['mode']
                assert im.getexif().get(274)==e['exif_orientation']
                assert hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()==e['decoded_rgb_sha256']
        data=z.read(trace['mask']['retained_mask'])
        assert hashlib.sha256(data).hexdigest()==trace['mask']['sha256'] and f'{binascii.crc32(data):08x}'==trace['mask']['zip_crc32_hex']
        mask=np.asarray(Image.open(io.BytesIO(data)))
        assert mask.shape==(1024,1280)
        dist={i:distance_transform_edt(mask==i) for i in labels.values()}
        for a in field['anchors']+field['queries']:
            x,y=a['x'],a['y']; name=a.get('mineral',gt.get(a['id']))
            k=labels[name]; assert mask[y,x]==k
            m=dist[k][y,x]; assert m>=16
            mine=min(mine,m);n+=1
print(f'{n} labeled anchor/query positions and optimized JPEG/pixel hashes, original provenance record links, and retained-mask SHA/CRC checks pass; minimum mask-boundary distance {mine:.3f} px')
