"""Post-lock audit only. The reference solver does not use the ticket."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"solution"))
from restore import terminals, gaps, chains, draw, rack, cv2


def simple(folder):
    # A 1-D ridge matcher, ignoring angular relief, kerf and curvature.
    # Compare the outer 12 optical columns with a 10-column strip at the
    # negative lip. Use normal brightness vs derivative contrast.
    from scipy.ndimage import gaussian_filter1d
    films, casts = [], []
    for k in range(12):
        img = cv2.imread(str(folder/f"slips-{k+1:02d}.jpg"), 0)
        for j in range(16):
            u = 200*j+12
            v = img[30:1218, u:u+176].astype(float)
            films.extend([-v[:,:12].mean(1), -v[:,-12:].mean(1)])
    for k in range(24):
        img = cv2.imread(str(folder/f"relief-{k+1:02d}.jpg"), 0)
        for j in range(8):
            for a in [20,127]:
                u = j*240+a
                v = img[30:1218, u:u+93].astype(float)
                h = (v>36).sum(1)
                index = h[:,None] - np.arange(1,11)
                profile = v[np.arange(len(v))[:,None],index].mean(1)
                casts.append(gaussian_filter1d(profile,8,order=1))
    def norm(a):
        a = np.array(a)
        return (a-a.mean(1)[:, None]) / a.std(1)[:, None]
    return -(norm(films[:-2])@norm(casts).T).reshape(191,2,192,2).transpose(0,1,3,2)


def close(cost, phases, answer):
    # Find a minimum bottleneck different drawing, allowing arbitrary flips
    # and changes of order, not just single swaps. Stop at the first different
    # result at each threshold. Exhaust all results below it.
    for limit in np.unique(cost[(cost > 1.) & (cost < 2.)]):
        for order, steps in chains(cost, limit):
            other = draw(phases[order])
            if other != answer:
                return float(limit), order, steps, other
    raise RuntimeError("no rival under 2x calibration")


def main(record, folder):
    ticket = json.loads((record/"ticket.json").read_text())
    truth = json.loads((record/"result.json").read_text())
    order = np.argsort(ticket["inspection"])
    witness = np.array(ticket["witnesses"])
    flips = np.array(ticket["reversed"])
    ports = order[witness[:,None]+np.arange(2)]
    idx = (np.arange(191)[:,None], flips[:,None], np.arange(2), ports)
    a, b = terminals(folder)
    d, w = gaps(a,b)
    cost = np.maximum(d/.150,w/.075)
    signals = rack(folder)
    bits = signals > 0
    act = bits[order].astype(int)
    assert act.tolist() == ticket['actions']
    assert draw(act) == truth
    print("rack min signed contrast magnitude", round(abs(signals).min(), 2))
    print("max center and width rms", d[idx].max(), np.broadcast_to(w,d.shape)[idx].max())
    print("eligible individual lips", (cost<=1.).sum(), "true", (cost[idx]<=1.).sum())
    print("true max scaled", cost[idx].max())
    solutions = list(chains(cost, 1.))
    assert len(solutions) == 1
    assert solutions[0][0] == order.tolist()
    assert solutions[0][1] == [(*r, f) for r,f in zip(ports.tolist(),flips)]
    print("solutions",len(solutions))
    fixed = b.copy()
    fixed[:,:,1,:] = 3.
    v = simple(folder)
    v = np.stack(
                (np.stack((v[:,0,0],v[:,1,1]),1),np.stack((v[:,1,0],v[:,0,1]),1)),1)
    for label, m in [('edge profile',v),('straight bevel',gaps(a,fixed)[0]),
                     ('prediction alone',d)]:
        f = m.min(-1).sum(-1).argmin(-1)
        choices = m[np.arange(len(f)),f].argmin(-1)
        correct = choices == ports
        print(label, "correct ports",correct.sum(), "both",correct.all(-1).sum(),
              "flips", (f==flips).sum())
    # Signed systematic offset of one quarter pixel in the extracted lip.
    for delta in [-.25,.25]:
        jitter = b.copy()
        jitter[:,:,0] += delta/22.
        dev, width = gaps(a,jitter)
        cap = np.maximum(dev/.150,width/.075)
        print("quarter pixel",delta,"max",cap[idx].max(),"solutions",
              sum(1 for _ in chains(cap,1.)))
    print("rack order",draw(bits.astype(int)),"silent rack",draw(np.zeros_like(act)))
    print("no hold",draw_nolatch(act),"no priority",draw_late_turn(act))
    swapped = act.copy()
    swapped[::2], swapped[1::2] = act[1::2], act[::2]
    print("swap staves between casts", draw(swapped))
    print("GT",truth)
    limit, other, steps, out = close(cost,bits,truth)
    print("first different drawing",limit,out)
    before = order.tolist()
    print("differing staves",sum(i!=j for i,j in zip(before,other)))
    print("rival order zero-based",other)
    for k,(i,j,f) in enumerate(steps):
        for p,slot in enumerate((i,j)):
            if slot != ports[k,p] or f != flips[k]:
                true = (k,flips[k],p,ports[k,p])
                alt = (k,f,p,slot)
                def port(q):
                    return [int(x)+1 for x in q] + [round(d[q],5),
                                                    round(np.broadcast_to(w,d.shape)[q],5)]
                print("slip, orientation, side, slot, RMSs",port(true),port(alt))
                if cost[alt]==limit:
                    def offsets(q):
                        sh,rev,r,s = q
                        h = b[s,r,1]
                        x = (h-5.)/8
                        if r != rev:
                            x = 1.-x
                        aa,bb,cc = a[sh,:3]
                        return b[s,r,0]-(aa+x*(bb+x*cc))
                    print("limiting row errors mm", offsets(true).round(3),offsets(alt).round(3))


def play(a, latch=True, late_turn=False):
    pos, step = 0j, 1j
    peak, first = 0, 0
    for k, phases in enumerate(a):
        for j in sorted([1,0] if late_turn else [0,1], key=lambda r: phases[r]):
            if latch and k and a[k-1,j] and not phases[j]:
                continue
            if j:
                pos += step
            else:
                step *= -1j
        q = int(pos.real**2 + pos.imag**2)
        if q>peak:
            peak, first = q,k+1
    return [int(pos.real), int(pos.imag), peak, first]


def draw_nolatch(a):
    return play(a,latch=False)


def draw_late_turn(a):
    return play(a,late_turn=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("record", type=Path)
    p.add_argument("folder", type=Path)
    main(**vars(p.parse_args()))
