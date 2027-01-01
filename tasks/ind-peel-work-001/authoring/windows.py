"""Apply the same fitted physical model to neighboring fields on the original camera."""
import json
import sys
from pathlib import Path
import cv2
import hashlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'solution'))
import solver


def shifts(root):
    record=json.loads((HERE/'source.json').read_text())
    x,y,w,h=record['crop_xywh']
    bank={delta:[] for delta in (-64,-32,0,32,64)}
    for item in record['row_keys'].values():
        name=root/item['member']
        assert hashlib.sha256(name.read_bytes()).hexdigest()==item['sha256']
        photo=cv2.imread(str(name),cv2.IMREAD_UNCHANGED)
        for delta, frames in bank.items():
            frames.append(photo[y:y+h,x+delta:x+delta+w].copy())
    for delta, frames in bank.items():
        profiles=solver.measurements(frames,axis=480-delta)
        estimate=solver.report(profiles)[0]
        yield dict(shift_px=delta,source_x=x+delta,**estimate)


if __name__=='__main__':
    print(json.dumps(list(shifts(Path(sys.argv[1]))),indent=2))
