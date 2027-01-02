"""Print a side-by-side SVG of the interpenetration test from check_overlap.py."""

from check_overlap import points, D, states, np


def penetration(a, p, edge=1.0):
    w = np.rint(2 * p + 239.5).astype(int)
    indices = np.flatnonzero(((w >= 0) & (w < 480)).all(1))
    for k in range(3):
        x = w[indices, (k + 1) % 3]
        y = w[indices, (k + 2) % 3]
        u = a[2 * k][y, x]
        v = a[2 * k + 1][y, x]
        z = p[indices, k]
        indices = indices[(z > u + edge) & (z < v - edge) & (u > -120)]
    return indices


print(
    '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="620" viewBox="0 0 1120 620">'
)
print('<rect width="100%" height="100%" fill="#122431"/>')
for i, (name, links, pose) in enumerate(states()):
    layers = []
    for k, other, color in [("L", "I", "#55c7bf"), ("I", "L", "#ffc078")]:
        U, p = pose[k]
        V, q = pose[other]
        world = points[k] @ U.T + p
        bad = penetration(D[other], (world - q) @ V)
        layers.append((world[:, [0, 1]], bad, color))
    pile = np.vstack([a for a, b, c in layers])
    centre = (pile.max(0) + pile.min(0)) / 2
    scale = 460 / np.ptp(pile, axis=0).max()

    def layer(xy, colour, r):
        xy = (xy - centre) * scale + [280 + 560 * i, 340]
        path = " ".join(f"M{x:.1f},{y:.1f}h0.1" for x, y in xy)
        if path:
            print(
                f'<path d="{path}" stroke="{colour}" stroke-linecap="round" stroke-width="{r}"/>'
            )

    for a, b, c in layers:
        layer(a[::4], c, 2.1)
    for a, b, c in layers:
        layer(a[b], "#ff414c", 3.3)
    count = sum(len(b) for a, b, c in layers)
    print(
        f'<text x="{280 + 560 * i}" y="49" text-anchor="middle" font-family="sans-serif" font-size="19" fill="white">{name} contact / {count} interior samples at L and I</text>'
    )
print("</svg>")
