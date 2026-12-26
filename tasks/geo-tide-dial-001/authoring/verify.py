"""Offline independent cross-checks, measurement tolerance and shortcut tests."""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
from PIL import Image
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'solution'))
from solve import READ,extract,answer
from build import records

PUBLIC=ROOT/'environment'/'assets'
def check(key,thresholds,scales,source,gold,raw_dir):
    file=PUBLIC/(key+'.png')
    with Image.open(file) as image:
        assert not image.info and image.size==(3000,3240)
    assert sha256(file.read_bytes()).hexdigest()==source['charts'][key]['png_sha256']
    panels=extract(file,scales)
    vals=np.vstack([p['cm'] for p in panels])
    inferred=answer(vals,thresholds)
    assert inferred==gold
    item=source['charts'][key]
    assert list(np.array(thresholds)*10)==item['thresholds_mm']
    raw=np.array(records(source,item,raw_dir))/10
    assert answer(raw,thresholds)==gold
    assert np.max(np.abs(raw-vals))<0.30
    # With a calibrated centre, each dot may move anywhere in a 2 px disk.
    # Worst-case angular ordering remains strictly separated on every dial.
    separators=[]
    for p in panels:
        shifts=np.rad2deg(np.arcsin(2/p['distance']))
        separators.extend(np.abs(np.diff(p['degrees']))-shifts[1:]-shifts[:-1])
    assert min(separators)>0
    # Differencing two independent channels costs the sum of absolute gains.
    A,B,C,D=vals
    a,b,g,h=thresholds
    gains=np.abs([p['gain'] for p in panels])
    speed=np.array([gains[0],gains[1],gains[2]+gains[3],gains[2]+gains[3]])
    margins=np.stack([A-a,b-B,C-D-g,C-D-h])
    min_px=np.min(np.abs(margins)/speed[:,None])
    assert min_px>2
    # Stronger bound: dots +/-2 px AND both independently fitted arc radii
    # +/-1 px. Each affine reading lies between common +/-1 px shifts of
    # the two boundaries, since all dots remain strictly in range.
    assert all(p['distance'].min()>p['inner']+3 and p['distance'].max()<p['outer']-3 for p in panels)
    assert min_px>3
    # Incorrect shortcuts. Keep all other information (including the labels).
    def mapping(p,sc,center=None):
        u,v=sc
        center=p['center'] if center is None else center
        r=np.linalg.norm(p['points']-np.array(center),axis=1)
        return u+(r-p['inner'])*(v-u)/(p['outer']-p['inner'])
    heuristic={
        'sort_by_x': [p['cm'][np.argsort(p['points'][:,0])] for p in panels],
        'assume_clockwise':[p['cm'] if p['degrees'][1]>p['degrees'][0] else p['cm'][::-1] for p in panels],
        'assume_outward_increases':[mapping(p,sorted(sc)) for p,sc in zip(panels,scales)],
        'force_crop_center':[mapping(p,sc,(700,700)) for p,sc in zip(panels,scales)],
        'force_first_calibration':[mapping(p,scales[0]) for p in panels],
        'match_nearest_angle':[p['cm'][np.argmin(np.abs((panels[0]['degrees'][:,None]-p['degrees']+180)%360-180),axis=1)] for p in panels],
    }
    changes={k:answer(data,thresholds)!=gold for k,data in heuristic.items()}
    changes['copy_base_to_tight']=inferred['base']!=inferred['tight']
    assert all(changes.values()),changes
    return dict(dots=int(vals.size),windows=[len(inferred[m]) for m in ('base','tight')],
                max_error_cm=round(float(np.max(np.abs(raw-vals))),4),
                min_per_dot_radial_margin_px=round(float(min_px),4),
                min_angular_clearance_after_2px_degrees=round(float(min(separators)),3),
                signed_angular_steps_degrees=[round(float((p['degrees'][-1]-p['degrees'][0])/71),3) for p in panels],
                arc_radii_px=[[p['inner'],p['outer']] for p in panels],
                shortcut_rejected=changes)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,help='directory holding the six archived NOAA responses')
    args=parser.parse_args()
    source=json.loads((HERE/'source.json').read_bytes())
    gold=json.loads((ROOT/'tests'/'gt.json').read_bytes())
    summary={k:check(k,levels,scales,source,gold[k],args.raw) for k,(levels,scales) in READ.items()}
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
