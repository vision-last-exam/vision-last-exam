"""Check the documented pump delivery against the measured axial waveforms.

Pass the original data archive or its unpacked root. The solver never sees
these axial records. Neither mask nor pump delivery is fitted to predictions.
"""
import json
from pathlib import Path
import sys
import numpy as np

from controls import curve, fit, read
from rebuild import TASK, Scanner, DX, DZ, Z, X, wall


def profiles(scanner):
    m = scanner.load(50, 'mag')[0]
    raw = scanner.load(50, 'FH')
    cz,cx,r = wall(m)
    dist = np.hypot((Z-cz[:,None,None])*DZ, (X-cx[:,None,None])*DX)
    y = np.arange(228,316)
    u = (raw[:,y].astype(float)/2047.5-1)*50
    out = []
    for extra in (0., .1875, .375, .5625):
        mask = dist < (r+extra)[:,None,None]
        rates = (u*mask).sum((2,3))*0.01*DZ*DX
        for lo,hi in ((240,300),(228,239),(301,315)):
            p = np.median(rates[:,(y>=lo)&(y<=hi)],axis=1)
            out.append((extra,lo,hi,p))
    return out


def bounds(pred, shape):
    # Fit no bias. Vary only the hypothetical scale of the recorded delivery.
    # min_j ||p - m*s_j||^2/N <= (m*sd(s)/2)^2; best j fixed for m>0.
    s = shape / shape.mean()
    a = np.mean(s*s) - s.var()/4
    b = max(np.mean(pred*np.roll(s,j)) for j in range(len(pred)))
    d = b*b - a*np.mean(pred**2)
    if d < 0:
        return []
    return sorted(round(float(u),6) for u in [(b-np.sqrt(d))/a,(b+np.sqrt(d))/a])


def inspect(scanner):
    fixed = profiles(scanner)
    key = np.array(json.loads((TASK/'tests/gt.json').read_text())['flow_ml_s'])
    origin = next(p for pad,y,_,p in fixed if pad == .375 and y == 240)
    np.testing.assert_allclose(key, origin * 4.2 / origin.mean(),atol=1e-5)
    answers = {f:np.array(json.loads((TASK/'authoring'/(f+'.json')).read_text())['flow_ml_s'])
               for f in ('visual','visual_repeat')}
    answers['reference'] = fit(*read(TASK/'environment/assets'))
    out = {}
    for model,x in answers.items():
        score = curve(x,key)
        out[model] = dict(released=score,
                          squared_error_fraction_from_mean=float(((x.mean()-key.mean())/score['rmse'])**2),
                          passing_delivery_interval_ml_s=bounds(x, key))
    records = []
    for pad,y0,y1,p in fixed:
        checks = {}
        for name,q in [('raw',p), ('250_ml_min',p*250/60/p.mean()), ('published',p*4.2/p.mean())]:
            checks[name] = {}
            for model,x in answers.items():
                r = curve(x,q)
                checks[name][model] = {'rmse':round(r['rmse'],6),'reward':r['reward']}
        records.append(dict(padding_mm=pad, rows=[y0,y1], raw_mean_ml_s=float(p.mean()), scores=checks))
    return dict(model=out, profiles=records)


if __name__ == '__main__':
    print(json.dumps(inspect(Scanner(Path(sys.argv[1]))), indent=2))
