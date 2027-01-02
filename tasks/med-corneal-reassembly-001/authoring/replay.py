"""Replay the task assets and reference values from the cited source files."""
import csv
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
prov = json.loads((root / 'authoring/provenance.json').read_text())['sources']
gt = json.loads((root / 'tests/gt.json').read_text())
src = Path(sys.argv[1])


def test_image(name, expected):
    with Image.open(root / 'environment/assets' / name) as im:
        np.testing.assert_array_equal(np.asarray(im), expected, err_msg=name)


from scipy.ndimage import median_filter, binary_dilation

def maps(f):
 im=np.array(Image.open(f).convert('RGB'))
 h,w=im.shape[:2];assert w==h
 # Independent of chart labels. Robust colour in a fixed centred 7.2 mm square.
 ix=np.rint(np.linspace(w/2-0.36*w,w/2+0.36*w,97)).astype(int)
 window=np.arange(-6,7)
 v=im[(ix[:,None,None,None]+window[None,None,:,None]),(ix[None,:,None,None]+window[None,None,None,:])].reshape(97,97,-1,3)
 valid=(np.ptp(v,axis=3)>12)&(v.max(axis=3)>25)
 z=np.nanmedian(np.where(valid[:,:,:,None],v.astype(float),np.nan),axis=2)
 z=np.nan_to_num(z,nan=210).astype('uint8')
 return np.stack([median_filter(z[:,:,i],size=3) for i in range(3)],axis=-1)

fields = ['pachy_thinnest_x','pachy_thinnest_y','pachy_thinnest_um','kmax_axis_deg']
records = {r['patient_code']+'_'+r['eye']: r for r in csv.DictReader(open(sys.argv[2]))}
images = {k: [maps(src / f'{eye}_{m}.png') for m in mods] for k, (eye, mods) in prov.items()}
radius = np.hypot(*np.mgrid[-48:49, -48:49])*0.075
mask = binary_dilation(np.logical_or.reduce([np.ptp(a, axis=2)<10 for seq in images.values() for a in seq])) | (radius>2.775)
for name, panels in images.items():
    for panel in panels:
        panel[mask] = 128
    if len(panels) == 1:
        panels.append(np.full_like(panels[0], 128))
    test_image(name+'.png', np.repeat(np.repeat(np.hstack(panels), 4, axis=0), 4, axis=1))
for key, (k, p, r) in gt.items():
    eye = prov[key][0]
    assert eye == prov[k][0] == prov[p][0]
    data = records[eye]
    assert abs(float(data['astig_value_D'])) >= 4
    assert '| ' + ' | '.join([r] + [data[f] for f in fields]) + ' |' in (root/'instruction.md').read_text()
print("All source checks passed")
