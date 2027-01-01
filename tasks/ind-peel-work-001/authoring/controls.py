"""Controls that discard the spatial shape or assume a fixed lever arm."""
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'solution'))
import solver as s


def estimate(force, gap):
    return dict(work_mJ=float(np.dot(np.diff(gap[1:]),(force[1:-1]+force[2:])/2)),
                end_N=float(force[-1]))


def check():
    frames=s.read_frames(ROOT/'environment/assets')
    ref=json.loads((ROOT/'tests/gt.json').read_text())
    profile=s.measurements(frames)
    oracle,gap,force=s.report(profile)
    def score(x):
        errors={k:100*abs(v/ref[k]-1) for k,v in x.items()}
        return dict(answer=x,error_percent=errors,reward=int(max(errors.values())<=10))
    seq=np.stack(frames)
    w=np.stack([s.width(f)-s.width(frames[0]) for f in frames[1:]])
    base={'fixed compliance, fitted opening':score(estimate(gap*(134.452/6.133692),gap)),
          'constant load, fitted opening':score(estimate(np.full_like(force,134.452),gap))}
    cues={}
    for f in (50,90,130):
        cues[f'area > {f}']=(seq>f).mean(axis=(1,2))
    cues["brightness"]=seq.mean(axis=(1,2))
    cues={k:v[1:]-v[0] for k,v in cues.items()}
    cues.update({'mean opening':w.mean(1),'left opening':w[:,30:60].mean(1),
                 'right opening':w[:,-60:-30].mean(1),
                 'opening slope':w[:,250:].mean(1)-w[:,:60].mean(1)})
    for key,cue in cues.items():
        ratio=cue/cue[0]
        base[key]=score(estimate(134.452*ratio,6.133692*ratio))
    variations=[]
    for cut in [70,87,100]:
        for trim in [6,16]:
            for axis in [477,480,483]:
                m=s.measurements(frames,cut=cut,trim=trim,axis=axis)
                variations.append(dict(cut=cut,trim=trim,pin_x=axis,**score(s.report(m)[0])))
    return dict(reference=score(oracle),simple=base,variants=variations,
                effective_length_px=profile[:,0].tolist(),
                fitted_opening_mm=gap.tolist(),fitted_force_N=force.tolist())


if __name__=='__main__':
    print(json.dumps(check(), indent=2))
