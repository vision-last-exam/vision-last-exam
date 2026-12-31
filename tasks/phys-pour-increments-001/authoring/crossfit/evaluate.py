"""Cross-fit on seven calibration recordings only."""

from pathlib import Path
import sys
import numpy as np

TASK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TASK / "solution"))
import acoustic  # noqa: E402
import ridge  # noqa: E402
import vision  # noqa: E402
import baseline_vision  # noqa: E402
import baseline_ridge  # noqa: E402

sys.path.insert(0, str(TASK / "authoring"))
import build  # noqa: E402
from make_scene import balanced  # noqa: E402
from schedule import frame  # noqa: E402

IDS = tuple(range(19, 26))
STARTS = (30, 34, 38, 42)
ENDS = (62, 66, 70)
FRACTIONS = sorted(set(STARTS + ENDS + (54,)))
SCALE = np.pi * 3.25**2 / 10


def observations():
    root = Path(sys.argv[1])
    for capture in IDS:
        meta = build.CONFIG["camera"][str(capture)]
        assert (root / meta["filename"]).is_file()
        v, x, t = build.source(root, meta)
        full = np.median(build.levels(v), axis=0)
        for pct in FRACTIONS:
            i = frame(len(v), pct)
            sample = t[i]
            ref = [capture, i] in build.CONFIG["reference"]
            short = x[sample - 34560 : sample + 34560].astype(float)
            short *= 0.01 / np.sqrt(np.mean(short**2))
            short = np.rint(short * 32767).astype(np.int16)
            extended = x[sample - 36864 : sample + 36864].astype(float)
            # balanced normalizes independently per row. No test scene needed.
            probe = balanced(np.tile(extended, (12, 1)))[0, 2304:-2304]
            yield capture, pct, ref, full[i], build.visual(v, i), short, probe


def table():
    out = []
    for capture, pct, ref, truth, v, x, probe in observations():
        row = dict(capture=capture, pct=pct, ref=ref, truth=truth)
        row["old"] = baseline_vision.estimate(v)
        row["all"] = vision.estimate(v, minimum_motion=-np.inf)
        row["motion"] = vision.estimate(v)
        row["fast"] = vision.estimate(v, velocity=0.65)
        for kind, fn in [
            ("old", baseline_ridge.ridge),
            ("long", lambda a: baseline_ridge.fit(a, block=1200)[0]),
            ("wide", ridge.ridge),
        ]:
            row[kind + "_ref"] = fn(x) if ref else np.nan
            row[kind + "_probe"] = fn(probe) if pct in ENDS else np.nan
        if ref:
            row["cal_pair"] = acoustic.features(x)
        else:
            row["cal_pair"] = (np.nan, np.nan)
        if pct in ENDS:
            row["test_pair"] = acoustic.features(probe)
        else:
            row["test_pair"] = (np.nan, np.nan)
        out.append(row)
    return {key: np.array([row[key] for row in out]) for key in out[0]}


def evaluate(rows, visual, sound, exponent):
    result = []
    assert rows["ref"].sum() == 20
    for capture in IDS:
        held = rows["capture"] == capture
        train = ~held & rows["ref"]
        starts = held & np.isin(rows["pct"], STARTS)
        ends = held & np.isin(rows["pct"], ENDS)
        assert starts.sum() == 4 and ends.sum() == 3 and train.sum() in (17, 18)
        # Only paired optical and audio clip estimates enter the calibration.
        key = "wide" if sound == "texture" else sound
        f = rows[key + "_ref"][train]
        line = np.polyfit((500 / f) ** exponent, rows[visual][train], 1)
        probe = rows[key + "_probe"][ends]
        later = np.polyval(line, (500 / probe) ** exponent)
        if sound == "texture":
            later = acoustic.fit_predict(
                rows["cal_pair"][train], rows[visual][train], rows["test_pair"][ends]
            )
        pred = (rows[visual][starts, None] - later[None, :]) * SCALE
        true = (rows["truth"][starts, None] - rows["truth"][ends][None, :]) * SCALE
        result.append(pred - true)
    return np.stack(result)


def report(err):
    d = np.abs(err)
    return (
        f"{err.mean():6.2f} {d.mean():6.2f} {np.mean(d**2) ** 0.5:6.2f} "
        f"{np.percentile(d, 95):6.2f} {d.max():6.2f} "
        f"{(d <= 18).sum():2d}/{d.size:2d} {(d.max(axis=(1, 2)) <= 18).sum()}/{len(d)}"
    )


def main():
    rows = table()
    print("Optical MAE and maximum absolute error in pixels over all 56 clips")
    for name in ("old", "all", "motion", "fast"):
        delta = abs(rows[name] - rows["truth"])
        print(f"{name:8s} {delta.mean():6.3f} {delta.max():6.3f}")
    print("All errors in mL. Positive indicates overestimation.")
    print("visual   sound   exp   bias    MAE   RMSE    p95    max <=18   all12")
    candidates = [
        ("old", "old", 2),
        ("all", "old", 2),
        ("motion", "old", 2),
        ("motion", "long", 2),
        ("motion", "wide", 1),
        ("motion", "wide", 1.5),
        ("fast", "wide", 2),
        ("motion", "wide", 2),
        ("motion", "texture", 2.5),
    ]
    for v, s, e in candidates:
        err = evaluate(rows, v, s, e)
        print(f"{v:8s} {s:6s} {e:4.1f} {report(err)}")
    print("Last candidate by held capture")
    for capture, fold in zip(IDS, err):
        print(f"{capture:19d} {report(fold[None])}")


if __name__ == "__main__":
    main()
