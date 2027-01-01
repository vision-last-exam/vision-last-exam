"""Plot the two best boundary fits at one specified setting. Write SVG to stdout."""

from clearance import data, test, np


def panel(letter, r, y):
    u, v, X, F = data(140)
    a = np.deg2rad(r["tilt"])
    x = np.arange(40, 181)
    s = u[x] - np.median(u[x])
    gx = r["x"] + (x - (X[0] + X[-1]) / 2) * np.cos(a) - s * np.sin(a)
    upper = (x - (X[0] + X[-1]) / 2) * np.sin(a) + s * np.cos(a)
    lower = np.interp(gx, np.arange(len(v)), v)
    upper -= np.max(upper - lower)
    gap = lower - upper
    assert abs(max(gap) - r["gap"]) < 1e-7
    a = (gx - gx[0]) * 5 + 74
    b = y + (upper - 40) * 5
    c = y + (lower - 40) * 5

    def path(xx, yy):
        return " ".join(f"{q:.2f},{w:.2f}" for q, w in zip(xx, yy))

    def line(z, color):
        return f'<polyline points="{path(a, z)}" fill="none" stroke="{color}" stroke-width="2.8" stroke-linejoin="round"/>'

    i = gap.argmax()
    print(
        f'<text x="28" y="{y - 7}" font-size="19" font-weight="700">{letter} third   ·   largest residual opening {gap[i]:.2f} px</text>'
    )
    print(f'<path d="M{path(a, b)} L{path(a[::-1], c[::-1])}Z" fill="#ffe1bd"/>')
    print(line(b, "#007268"), line(c, "#333b66"))
    print(f'<path stroke="#b53d18" stroke-width="3" d="M{a[i]} {b[i]}V{c[i]}"/>')
    for i in (0, 20, 40, 60, 80, 100, 120, 140):
        print(
            f'<text x="{a[i]}" y="{y + 191}" font-size="14" text-anchor="middle">{x[i]}</text>'
        )


if __name__ == "__main__":
    r = test(140, 1, 3)
    print("""<svg xmlns="http://www.w3.org/2000/svg" width="850" height="565" viewBox="0 0 850 565">
    <rect width="850" height="565" fill="#f7f8fb"/>
    <g font-family="sans-serif" fill="#162e42"><text x="28" y="30" font-size="17">
    <tspan fill="#007268">X lower edge</tspan>   /   <tspan fill="#333b66">F upper edge</tspan>   /   <tspan fill="#b53d18">maximum separation</tspan>   ·   same scale on both axes</text>""")
    panel("Left", r["L"], 72)
    panel("Right", r["R"], 318)
    print(
        '<text x="28" y="548" font-size="15">Ticks are original X columns. Threshold 140, nominal scale, tilt up to 3 degrees.</text></g></svg>'
    )
