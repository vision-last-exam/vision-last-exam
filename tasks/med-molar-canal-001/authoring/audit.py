"""Independent full-crop distance transforms and round-trip checks. Same input as build.py."""
from pathlib import Path
import json
import sys

import nibabel as nib
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1])
gt = json.loads((root/'tests/gt.json').read_text())
ans = json.loads((root/'solution/reference.json').read_text())
checked = 0
for key, n in zip('ABC', [1, 3, 2]):
    image = np.asarray(nib.load(src/f'image/img{n:04}.nii.gz').dataobj, dtype=np.float32)
    masks = np.asarray(nib.load(src/f'label/label{n:04}.nii.gz').dataobj)
    for side, offset, canal, fdis in [('L', 256, 36, (36,37,38)), ('R', 56, 35, (46,47,48))]:
        stack = key + side
        crop = np.s_[offset:offset+128, 84:276, 40:200]
        m = masks[crop]
        for sheet in range(10):
            im = Image.open(root/f'environment/assets/{stack}_{sheet:02}.png')
            assert im.size == (512,768) and im.mode == 'L' and not im.info
            for i in range(16):
                row, col = divmod(i,4)
                xy = np.asarray(im)[row*192:row*192+192,col*128:col*128+128].T
                expected = np.clip((image[crop][:,:,sheet*16+i]+500)*255/3500,0,255)
                assert np.max(abs(xy-expected)) < 0.501
        dt = distance_transform_edt(m != canal)
        for fdi in fdis:
            label = fdi-12 if side == 'L' else fdi-14
            t = str(fdi)
            present = np.any(m == label)
            assert present == (t in gt[stack]) == (t in ans[stack])
            if not present:
                continue
            a,b = ans[stack][t]
            d = dt[m == label].min()
            assert m[tuple(a)] == label and m[tuple(b)] == canal
            assert int(round(d*d)) == gt[stack][t]['d2'] == sum((i-j)**2 for i,j in zip(a,b))
            checked += 1
print('Verified', checked, 'tooth pairs, six stacks and 960 native slices')
