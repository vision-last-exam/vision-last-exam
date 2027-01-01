"""PNG-only photometry and visual audit at fixed published centers."""

import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "solution"))
from field import A, read, patches, norm, unit
from halos import D, X, Y, profile
from solve import compact


def measurements(cube, pos, fg, scale=1.5):
    cut = patches(cube, fg[None], 60)[:, 0]
    if np.array_equal(fg, pos):
        model = np.broadcast_to(
            np.median(cut[:, (D > 14) & (D < 40)], 1)[:, None, None], cut.shape
        )
    else:
        model, par = profile(cut)
        print("ellipse x,y,angle,q", (par[:2] + fg).round(3), par[2:4].round(4))
    x, y = pos - fg + 60
    radius = np.hypot(X + 60 - x, Y + 60 - y)
    ann = (radius > 14) & (radius < 40)
    h = compact(cut - model, scale)
    h = np.concatenate([h, h.mean(0, keepdims=True)])
    med = np.median(h[:, ann], 1)
    sig = 1.4826 * np.median(abs(h[:, ann] - med[:, None]), 1)
    contrast = h - med[:, None, None]
    sn = contrast / sig[:, None, None]
    w = sn[-1]
    peaks = (w == maximum_filter(w, 7)) & (radius <= 20) & (w >= 6)
    yy, xx = np.where(peaks)
    print("S/N >= 6 within 20", np.c_[xx + fg[0] - 60, yy + fg[1] - 60, w[peaks]].round(2))
    if np.array_equal(fg, [1316, 1493]):
        for width in (1, 1.25, 1.5, 2, 2.5, 3):
            field = gaussian_filter(cut.mean(0), width)
            assert not np.any((field == maximum_filter(field, 7)) & (radius <= 15))
    raw = gaussian_filter(cut.mean(0), scale)
    print("raw maxima", np.sum((raw == maximum_filter(raw, 7)) & (radius <= 15)))
    # Curvatures at the catalog position on the detection scale.
    a = 2 * w[y, x] - w[y, x - 1] - w[y, x + 1]
    b = 2 * w[y, x] - w[y - 1, x] - w[y + 1, x]
    c = (w[y - 1, x + 1] + w[y + 1, x - 1] - w[y - 1, x - 1] - w[y + 1, x + 1]) / 4
    ev = np.linalg.eigvalsh([[a, c], [c, b]])
    flux = contrast[:3, y, x]
    print(
        "model",
        model[:, y, x].round(3),
        "signal",
        flux.round(4),
        "unit",
        unit(flux).round(3),
        "noise",
        sig.round(4),
        "sn",
        sn[:, y, x].round(2),
        "curvature ratio",
        round(ev[0] / ev[1], 3),
    )
    if np.array_equal(pos, fg):
        assert w[y, x] > 6
    else:
        assert 6.5 <= w[y, x] <= 11 and (sn[:3, y, x] >= 6).sum() >= 2
        assert ev[0] >= 0.69 * ev[1] > 0
        assert np.all(radius[peaks & (radius > 3)] > 15)
    assert np.min(radius[peaks]) < 3
    return cut, model, sn, x, y, flux


def run():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cube = read(HERE.parent / "environment/assets")
    ref = json.loads((HERE.parent / "tests/expected.json").read_text())
    points = np.vstack([A, ref["counter_image_coords_xy"]])
    # Bright galaxy peak at B and the rounded catalog neighbor at C.
    centers = np.array([A, [1316, 1493], [1634, 445]])
    fig, axes = plt.subplots(3, 6, figsize=(14.6, 8.25))
    fig.subplots_adjust(0.085, 0.085, 0.99, 0.86, wspace=0.045, hspace=0.08)
    fig.text(
        0.086, 0.952, "One source in three positions", size=19, weight="bold", color="#273841"
    )
    fig.text(
        0.086,
        0.918,
        "Ticks mark the published centers. Each panel spans 49 pixels (1.96 arcsec).",
        size=11,
        color="#415866",
    )
    titles = [
        "Observed RGB",
        "Smooth light",
        "Residual stack",
        "01 residual",
        "02 residual",
        "03 residual",
    ]
    for ax, title in zip(axes[0], titles):
        ax.set_title(title, fontsize=12, color="#344a52", pad=8)
    colors = []
    signals = []
    for i, (pos, fg) in enumerate(zip(points, centers)):
        print("ABC"[i], pos)
        cut, model, sn, x, y, flux = measurements(cube, pos, fg)
        colors.append(unit(flux))
        signals.append(flux)
        k = (flux @ signals[0]) / (signals[0] @ signals[0])
        print("scaled A", round(k, 4), "residual", (flux - k * signals[0]).round(4))
        roi = np.s_[y - 24 : y + 25, x - 24 : x + 25]

        def stretch(v):
            return np.clip(0.1 + 0.13 * np.arcsinh(v / 0.13), 0, 1)

        raw = stretch(gaussian_filter(cut, (0, 1, 1))[::-1].transpose(1, 2, 0))
        smooth = stretch(gaussian_filter(model.mean(0), 1))
        panels = [raw, smooth, *[np.clip((sn[k] + 2) / 11, 0, 1) for k in (3, 0, 1, 2)]]
        for ax, im in zip(axes[i], panels):
            ax.imshow(im[roi], cmap="gray", vmin=0, vmax=1, interpolation="nearest")
            for sign in (-1, 1):
                for width, color in [(2.5, "#17232b"), (1.25, "#ffe9aa")]:
                    d = sign * np.array([6, 10])
                    ax.plot(24 + d, [24, 24], lw=width, color=color)
                    ax.plot([24, 24], 24 + d, lw=width, color=color)
            ax.set_axis_off()
        if i == 0:
            axes[i, 1].text(
                0.5, 0.09, "Local sky", ha="center", transform=axes[i, 1].transAxes, color="white"
            )
        axes[i, 0].text(
            -0.09,
            0.55,
            "ABC"[i],
            ha="right",
            va="center",
            weight="bold",
            fontsize=17,
            color="#273841",
            transform=axes[i, 0].transAxes,
        )
        axes[i, 0].text(
            -0.09,
            0.42,
            f"S/N {sn[3,y,x]:.1f}",
            ha="right",
            va="center",
            fontsize=11,
            color="#415866",
            transform=axes[i, 0].transAxes,
        )
    assert max(norm(np.array(colors) - colors[0])) < 0.2
    fig.text(
        0.086,
        0.036,
        "Left two columns share an asinh stretch. Residuals span -2 to +9 local standard deviations. S/N is measured at the ticks.",
        fontsize=11,
        color="#415866",
    )
    fig.savefig(HERE / "evidence_crops.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    run()
