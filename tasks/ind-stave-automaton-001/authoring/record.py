"""Build one unobserved billet and its mechanical work ticket before imaging."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d

N = 192
STEP = 12.0                      # 11 mm, two thin kerfs and a 0.5 mm slip
LENGTH = 54
RINGS = 10
RESOLUTION = 4                   # samples per axial mm


def ticket(seed, hardness=1.):
    rng = np.random.default_rng(seed)
    xs = np.arange(int(N * STEP * RESOLUTION) + 1) / RESOLUTION

    def field(scale, cols=RINGS):
        # Smooth figured growth along the grain. Bound the knots individually.
        raw = gaussian_filter1d(rng.normal(size=(xs.size, cols)),
                                scale * RESOLUTION, axis=0)
        return np.tanh(raw / np.std(raw))

    b = np.linspace(6., 48., RINGS) + rng.uniform(-.32, .32, RINGS)
    z = b + 1.0 * field(26., 1) + .56 * field(11.) + .11 * field(7.)
    g = (.245 * field(36., 1) + .057 * field(12.) + .010 * field(9.))
    c = -.5 / (35 + b) + .0032 * field(21.) * hardness
    thickness = .37 + .113 * field(14.)
    sheet = np.stack((z, g, c, thickness), axis=-1)
    # Two brass cams per stave, ratchets advance only on new lifts.
    action = rng.random((N, 2)) < [.5, .54]
    inspection = rng.permutation(N)
    t = dict(seed=seed, hardness=hardness, inspection=inspection.tolist(),
             actions=action.astype(int).tolist(),
             witnesses=rng.permutation(N-1).tolist(),
             reversed=rng.integers(2, size=N-1).tolist())
    # Vary the release of a corner plane over the width of each workpiece.
    t['corners'] = []
    for _ in range(N):
        co = []
        for _ in range(2):
            z = np.arange(217) / 4
            d = (3. + rng.uniform(-.27, .27)
                 + .41*np.sin(2*np.pi*z/rng.uniform(20.,39.) + rng.uniform(0, 6.28))
                 + .22*np.sin(2*np.pi*z/rng.uniform(10.,16.) + rng.uniform(0, 6.28))
                 + .10*np.sin(2*np.pi*z/rng.uniform(5.,10.) + rng.uniform(0, 6.28)))
            co.append(d.round(5).tolist())
        t['corners'].append(co)
    return sheet, t


def run(actions):
    """Signed lab ledger in complex-plane coordinates, north up."""
    w = 1j
    tip = 0j
    peak = 0
    first = 0
    journal = []
    release = [-10., -10.]
    for i, phases in enumerate(actions):
        lifts = [12*i + 2.5 + 6*p - 4 for p in phases]
        fired = [int(a > b) for a, b in zip(lifts, release)]
        for k in sorted(range(2), key=lambda k: lifts[k]):
            release[k] = lifts[k] + 8
            if fired[k]:
                if k == 0:
                    w *= -1j
                else:
                    tip += w
        r2 = int(tip.real**2 + tip.imag**2)
        if r2 > peak:
            peak = r2
            first = i+1
        journal.append([i+1, *lifts, *fired, int(w.real), int(w.imag),
                        int(tip.real), int(tip.imag), r2])
    return dict(final=[int(tip.real), int(tip.imag)], peak2=peak, first=first), journal


def save(folder, seed, hardness=1.):
    folder.mkdir(parents=True, exist_ok=True)
    sheet, obj = ticket(seed, hardness)
    ans, obj["ledger"] = run(obj["actions"])
    np.save(folder / "wood.npy", sheet)
    for name, data in [("ticket.json", obj), ("result.json", ans)]:
        (folder / name).write_text(json.dumps(data, indent=1)+"\n")
    lines = [f"{hashlib.sha256((folder / name).read_bytes()).hexdigest()}  {name}\n"
             for name in ["ticket.json", "wood.npy", "result.json"]]
    (folder / "sha256.txt").write_text("".join(lines))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("seed", type=int)
    p.add_argument("--hardness", type=float, default=1.)
    args = p.parse_args()
    save(**vars(args))
