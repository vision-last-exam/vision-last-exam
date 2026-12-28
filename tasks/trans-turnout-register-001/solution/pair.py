"""Pair upper/lower inspection crops using their public grayscale pixels."""

from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.fft import rfft, irfft
from scipy.optimize import linear_sum_assignment


def _signature(im, sign, n=24):
    """Predict the rail edges at the middle of the missing strip.

    Input rows start at the cut and go *away* from it. For each x at the
    center of the missing 17 rows, look 9 to 32 pixels into the crop along
    trial lines. The positive and negative extrema of the average horizontal
    gradient on such lines highlight long straight edges over isolated ties.
    sign converts slopes to the common top-to-bottom image convention.
    """
    a = im[:n]
    w = im.shape[1]
    grad = ndi.gaussian_filter1d(a, 1.4, axis=1, order=1)
    angles = np.arange(-30, 31) / 40
    dx = (np.arange(n) + 9)[None, :, None] * angles[:, None, None]
    tracks = np.clip(np.rint(dx).astype(int) + np.arange(w), 0, w - 1)
    g = grad[np.arange(n)[None, :, None], tracks].mean(1)
    hi, lo = g.max(0), g.min(0)
    mag = (abs(g) ** 4).sum(0) ** 0.25
    slope = (abs(g) ** 4 * angles[:, None] * sign).sum(0) / (mag**4 + 0.001)
    edges = np.array([hi, lo, hi - lo, slope * mag * 3, hi + lo])
    edges = ndi.gaussian_filter1d(edges, 1.5, axis=1)
    light = ndi.gaussian_filter1d(a[:12].mean(0), 4)
    rough = ndi.gaussian_filter1d(np.abs(grad).mean(0), 4)

    def unit(x):
        return x / max(np.linalg.norm(x), 0.01)

    v = np.vstack(
        [unit(edges), unit(light - light.mean()) * 0.56, unit(rough - rough.mean()) * 0.47]
    )
    stats = [np.mean(a), np.log(max(a.std(), 1e-6)), np.log(max((grad**2).mean() ** 0.5, 1e-6))]
    return v, np.array(stats)


def _approach_strength(im):
    """Use the perspective of the incoming track to break reflection ties.

    Across the far views and the clearest joins in this particular set the
    near left rail is nearly vertical, while the near right rail runs down
    and to the right. Test the same geometry in both versions of N over
    a long baseline, well below the cut. In F15 the snowy seam alone
    favors aligning unrelated posts instead of continuing the two rails.
    """
    g = np.abs(ndi.gaussian_filter1d(im, 1.6, axis=1, order=1)) ** 0.75
    y = np.arange(90, 288, 2)

    def support(xs, slopes):
        x = np.rint((y - 190)[None, :, None] * slopes[:, None, None])
        x = np.clip(x.astype(int) + xs, 0, im.shape[1] - 1)
        return g[y[None, :, None], x].mean(axis=1).max()

    left = support(np.arange(30, 216), np.arange(-6, 3) / 40)
    right = support(np.arange(216, 430), np.arange(11, 21) / 40)
    return left * right


def _scores(folder):
    def read(c):
        result = []
        for i in range(1, 50):
            with Image.open(Path(folder) / f"{c}{i:02}.png") as im:
                result.append(np.array(im.convert("L"), float))
        return result

    far, near = read("F"), read("N")
    f, fp = zip(*(_signature(im[::-1], -1) for im in far))
    n, np_ = zip(*(_signature(im[:, ::step], 1) for step in (1, -1) for im in near))

    # Zero padding prevents circular wraparound in the cross-correlations.
    a = rfft(np.array(f), n=900, axis=2)
    b = rfft(np.array(n), n=900, axis=2)
    sim = irfft(np.einsum("icr,jcr->ijr", a, b.conj()), n=900, axis=2)
    offsets = np.arange(-160, 161)
    sim = sim[:, :, offsets] - 0.05 * (offsets[None, None, :] / 100) ** 2
    delta = np.abs(np.array(fp)[:, None, :] - np.array(np_)[None, :, :])
    # Adjacent strips tend to have similar exposure, contrast and sharpness.
    score = (
        sim.max(2)
        - 0.20 * np.log(1 + (delta[:, :, 0] / 12) ** 2)
        - 0.065 * np.log(1 + (delta[:, :, 1] / 0.32) ** 2)
        - 0.08 * np.log(1 + (delta[:, :, 2] / 0.25) ** 2)
    )
    # Each orientation is judged against the same camera perspective.
    # This is an observation about these pictures, not a rule for cameras
    # generally. A weak preference is enough for the low-contrast joins.
    strength = np.array([_approach_strength(im[:, ::step]) for step in (1, -1) for im in near])
    score += 0.15 * np.log(np.maximum(strength, 1e-6))[None, :]
    return score, offsets[sim.argmax(2)]


def pairs(folder):
    """Maximize the joint score subject to using each near image once."""
    score, _ = _scores(folder)
    straight, reflected = score[:, :49], score[:, 49:]
    rows, cols = linear_sum_assignment(-np.maximum(straight, reflected))
    return {
        f"F{i+1:02}.png": {"near": f"N{j+1:02}.png", "flip": bool(straight[i, j] < reflected[i, j])}
        for i, j in zip(rows, cols)
    }


# Manual observations from the public images. Use the smaller N row numbers
# at the upper tips, after reflection. Ignore the nearer crossing in the last
# group. The comments identify landmarks and a view where the gap can be seen.
_TURNOUTS = [
    # Factory with a window band, bridge walkways. In F37 the short right
    # blade ends inside the running rail above the transverse bar.
    ("right", (1, 37, 41)),
    # Left siding beside the wooded slope and tall signal on the right.
    # F26 shows the right tip separated above two rectangular track plates.
    ("right", (2, 5, 26, 48)),
    # Straight left track, right branch around the end of a low paved island.
    # The right blade in F33 ends clearly inside the bright running rail.
    ("right", (3, 33)),
    # Station with a left loop, row of tall lamps and several small sheds.
    # F22 shows the free right tip beside the first transverse bar.
    ("right", (4, 19, 22, 35)),
    # Station with a parallel turnout on the right and a sharply curving
    # left platform track. The left tip in F29 is well clear of the rail.
    ("left", (6, 29)),
    # Woodland curve with a low indicator on the right, footway and railing
    # across a short bridge. In F07 the left blade stands off in the snow.
    ("left", (7, 9, 47)),
    # Yard fan with a low indicator next to the pole between the two tracks.
    # F08 and F32 have an isolated right blade just below the cut.
    ("right", (8, 23, 32)),
    # A second right-hand track curves away beside long exposed sleepers.
    # F24 shows the right blade ending close to the central switch linkage.
    ("right", (10, 24)),
    # Rock wall, depot ahead, diagonal merge from the left. In F42 the
    # left blade has a gap well above the diagonal merge in N.
    ("left", (11, 42, 45)),
    # Curves on a raised bed with a tall cabinet on the right and two
    # switch drives lower down. F12 shows a long gap on the left.
    ("left", (12, 13, 31, 34)),
    # Left-hand yard with parked wagons, tall chimney above the right bank.
    # The right blade stops short of the running rail in F30 and F15.
    ("right", (14, 15, 30, 40)),
    # Left loop, straight main line, bank on the right, three drive boxes
    # on the left. F28 shows the right tip isolated at the last drive.
    ("right", (16, 28, 44)),
    # Left bend between two tall signals. The rightmost branch curves
    # back on itself. F17 and F21 show daylight at the right tip.
    ("right", (17, 18, 21)),
    # Left siding with another split almost immediately beyond the X.
    # In F43 the right blade is visibly separate at the actuator.
    ("right", (20, 43)),
    # Broad industrial yard with a right fan and a second set of switch
    # blades nearer the camera. At the upper set in F25 the left is free.
    ("left", (25, 46)),
    # Gabled building at left, right loop near a level crossing. The
    # isolated left blade is prominent in F27 and visible in snow in F39.
    ("left", (27, 39)),
    # White houses on the outside of a bend and a trailing X in N. F38
    # shows the open left tip just above that X, before the guard rail.
    ("left", (36, 38, 49)),
]


def solve(folder):
    """Add the observed turnout memberships and gap sides to the pairs."""
    matched = pairs(folder)
    return [
        {"open_side": side, "surveys": {f"F{i:02}.png": matched[f"F{i:02}.png"] for i in members}}
        for side, members in _TURNOUTS
    ]
