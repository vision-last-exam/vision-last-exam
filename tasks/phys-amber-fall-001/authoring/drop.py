"""Record the impact history and assembly before either camera runs."""
import sys
from pathlib import Path
import numpy as np

N, K, R, D = 36, 5, 7, 6
Q = 3*N
P, H, M = 32, 400, 80
WIDTH = Q*P + 2*M
HEIGHT = D*H + 320
G = 9.81
DROP = .162
MASS = .010
ARM = .016
I0 = .000032
KICK = (2*G*DROP)**.5
K_SPRING = .005
THETA = .315


def structure(seed):
    rng = np.random.default_rng(seed)
    inlet = np.sort(rng.choice(N,K,replace=False))
    hand = rng.integers(2,size=(R,N))
    runs = []
    for i in range(R):
        row = []
        for j in range(D):
            # Assign the forming combs in overlapping bands.
            width = 19
            endpoints = [0,*range(rng.integers(5,20), Q, width),Q]
            order = np.concatenate([rng.permutation(np.arange(l,h))
                                    for l,h in zip(endpoints,endpoints[1:])])
            row.append(order)
        runs.append(row)
    return inlet, hand, np.array(runs)


def simulate(seed):
    inlet, hand, runs = structure(seed)
    active = np.isin(np.arange(N),inlet)
    log = []
    for row,mirror in zip(runs,hand):
        down = active.repeat(3)
        for rank in row:
            down = down[np.argsort(rank)]
        balls = down.reshape(N,3)
        # x grows rightward. Positive angular motion clockwise on camera.
        radii = ARM*(2*np.arange(3)-1-2*mirror[:,None])
        masses = MASS*ARM/np.abs(radii)
        angular = (KICK*masses*balls*radii).sum(axis=1)
        inertia = I0+(masses*balls*radii**2).sum(axis=1)
        peak = angular/np.sqrt(inertia*K_SPRING)
        # A spring-driven tow bar is tripped on reaching either stop.
        active = abs(peak) > THETA
        log.append((balls,angular,inertia,peak,active))
    return dict(seed=seed, inlet=inlet, hand=hand, runs=runs, **{
        name: np.array(vals) for name,vals in zip(
            ('down','angular','inertia','peak','active'),zip(*log))})


if __name__ == '__main__':
    dest = Path(sys.argv[2])
    with dest.open('xb') as fp:
        from mechanics import motions
        log=simulate(int(sys.argv[1]))
        np.savez_compressed(fp,**log,**motions(log))
