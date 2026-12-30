"""More optimistic controls using the public images and actual calibration code."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from restore import terminals, gaps, rack


def random_pass(actions, target):
    rng = np.random.default_rng(81490)
    best = first = x = y = phi = np.zeros(20000, int)
    p = actions[0]
    permutations = np.array([rng.permutation(192) for _ in range(len(x))])
    for t in range(192):
        q = actions[permutations[:,t]]
        turn, step = (q | ~p).T if t else np.ones_like(q).T
        yaw_later = q[:,0] & ~q[:,1]
        direction = (phi + (turn & ~yaw_later)) % 4
        x = x + step * ((direction==1).astype(int)-(direction==3))
        y = y + step * ((direction==0).astype(int)-(direction==2))
        phi = (phi+turn)%4
        r2 = x*x+y*y
        first = np.where(r2>best,t+1,first)
        best = np.maximum(r2,best)
        p = q
    ok = (x == target['final'][0]) & (y==target['final'][1])
    print("20000 orders sampled, final right",ok.sum(),"all right",
          (ok & (best == target['peak2']) & (first==target['first'])).sum())


def compare(folder, record):
    r = json.loads((record/'ticket.json').read_text())
    answer = json.loads((record/'result.json').read_text())
    order = np.argsort(r["inspection"])
    ports = order[np.array(r["witnesses"])[:,None]+np.arange(2)]
    slips, cams = terminals(folder)
    random_pass(rack(folder)>0, answer)
    for label in ["no slip slope", "straight grain", "flat bevel", "full curve"]:
        a,b = slips.copy(),cams.copy()
        if label == "no slip slope":
            a[:,0] += .5*a[:,1]+.25*a[:,2]
            a[:,1:3] = 0.
        if label == "straight grain":
            a[:,0] -= a[:,2]/6
            a[:,1] += a[:,2]
            a[:,2] = 0.
        if label == "flat bevel":
            b[:,:,1] = 3.
        d,w = gaps(a,b)
        flips = d.min(-1).sum(-1).argmin(-1)
        local = d[np.arange(len(d)),flips]
        hung = np.stack([linear_sum_assignment(cost)[1]
                         for cost in local.transpose(1,0,2)],1)
        print(label, "greedy ports", (local.argmin(-1)==ports).sum(),
              "assignment ports",(hung==ports).sum(), "both",
              (hung==ports).all(1).sum())


if __name__ == '__main__':
    compare(*map(Path,sys.argv[1:]))
