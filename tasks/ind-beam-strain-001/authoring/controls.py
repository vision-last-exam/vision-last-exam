"""Optical controls. The measured vector is used only for scoring."""
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec
import json
import numpy as np


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def error(x,key):
    return float(np.linalg.norm(x-key)/np.linalg.norm(key))


def generic(m,e,key):
    """Measure local curvature directly with polynomial fits in physical units."""
    ans = []
    for k in ['on','off','both']:
        inputs = [m.points(e,i) for i in (0,2) if k in ('both','on' if i==0 else 'off')]
        t,x,y = map(np.concatenate,zip(*inputs))
        for half_width in (.035,.055,.08,.12,.24):
            ok = ((abs(x-.2343)<half_width) & (x>=0) & (x<=m.L) & (abs(y)<.024))
            u = (x[ok]-.2343)/half_width
            w = np.column_stack([np.ones(len(u)),m.basis(t[ok]).reshape(-1,4)])
            for order in range(2,7):
                X = np.polynomial.polynomial.polyvander(u,order)
                design = (X[:,:,None]*w[:,None,:]).reshape(len(u),-1)
                beta = np.linalg.lstsq(design,y[ok],rcond=None)[0].reshape(-1,5)
                # Differentiate twice and multiply curvature by half-thickness.
                coeff = beta[2,1:].reshape(2,2)*1000/half_width**2
                ans.append(dict(events=k,width_mm=round(half_width*1e3),
                                order=order,error=error(m.feature(coeff),key)))
    return ans


def assess(m,assets,key,clocks,answers):
    e = m.read(assets)
    t,x,y = m.points(e)
    choices = {}
    def assess_one(label,points=(t,x,y),length=m.L,xg=.2343,**kw):
        modes = m.estimate(points,length=length,**kw)
        strain = m.feature(m.at_gauge(modes,length=length,location=xg))
        choices[label] = dict(relative_error=error(strain,key),vector=strain.tolist())
        return strain
    oracle = assess_one("leading edge")
    for phase in (0.,.25,.75,1.):
        assess_one(f"bin {phase}",m.points(e,phase=phase))
    for mm in (.75,1.,2.,2.5,3.):
        assess_one(f"cutoff {mm} mm",huber=mm*.001)
    for j in (1,2,3,5,6):
        assess_one(f"fits {j}",rounds=j)
    for distance in (.04,.08,.12):
        assess_one(f"skip first {distance} m",xmin=distance)
    for i in [0,1]:
        # Alternating columns use disjoint sensor sites.
        copy = e[0].copy()
        copy[:,:,i::2,:]=0
        assess_one(f"column split {i}",m.points((copy,e[1])))
    for r in [-1,1]:
        assess_one(f"station {r} pixel",xg=.2343+.0014*r)
        assess_one(f"length {r} pixel",length=m.L+.0014*r)
    off = m.points(e,2)
    assess_one("falling edge",off)
    assess_one("combined edges",tuple(map(np.concatenate,zip((t,x,y),off))))
    # A zero second mode gives the best single-tone result possible.
    first_only = error([key[0],0.,0.],key)
    paths = dict(oracle=oracle,**answers)
    clock = {}
    for k,u in paths.items():
        scores = [error(u,np.array(r['strain'])) for r in clocks]
        clock[k] = dict(low=min(scores),high=max(scores),passes=sum(y<=.25 for y in scores))
    return dict(generic=generic(m,e,key),optical=choices,clock=clock,
                best_possible_first_only=first_only,clock_disagreement=max(
                    error(np.array(row['strain']),key) for row in clocks))


if __name__=="__main__":
    task = Path(__file__).resolve().parent.parent
    spec = spec_from_file_location("beam",task/"solution/compute.py")
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
    assets = task/"environment/assets"
    key = np.array(load(task/"tests/gt.json")["strain"])
    aut = task/"authoring"
    answers = {n:np.array(load(aut/(n+".json"))["strain"])
               for n in ["visual","visual_repeat","prompt","auxiliary"]}
    print(json.dumps(assess(m,assets,key,load(aut/"clock.json"),answers),indent=2))
