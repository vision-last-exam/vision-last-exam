"""Controls for the full linkage. Compare automatic and morphology-guided assignments."""

from pathlib import Path
import sys, json, contextlib, io
from collections import Counter
import numpy as np
from scipy.ndimage import gaussian_filter

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from infer import inputs, bands, correlate, fit, refine, result, AIR


def main(folder):
    reg = folder.parent / "correspondence.json"
    if not reg.exists():
        reg = root / "authoring/correspondence.json"
    m = json.loads(reg.read_text())
    ids = {k: [Path(f).name[:8] for f in v] for k, v in m.items()}
    target = np.array([ids["Y"].index(x) for x in ids["M"]])
    truth = result(target)
    remaining = set(range(40)) - set(target)
    ms, ys = (inputs(folder, k) for k in "MY")
    bins = Counter()
    rates = Counter()
    for lo, hi in [(0, 1.5), (0.7, 3), (1, 6), (2, 10)]:
        for variant in ["signed", "absolute", "gradient"]:

            def prep(a):
                x = bands(a, lo, hi)
                if variant == "signed":
                    return x
                if variant == "absolute":
                    x = np.abs(x)
                else:
                    x = np.hypot(*np.gradient(x, axis=(1, 2)))
                x = x - gaussian_filter(x, (0, hi, hi), mode="mirror")
                return x / np.sqrt(np.sum(x * x, axis=(1, 2), keepdims=True))

            d = correlate(prep(ms), prep(ys), 32)
            for z in [3, 8, 16, 32]:
                q = d[:, :, 32 - z : 33 + z, 32 - z : 33 + z]
                p, n = q.max((-1, -2)), -q.min((-1, -2))
                for sign, s in zip(
                    ("positive", "negative", "either"), (p, n, np.maximum(p, n))
                ):
                    est = fit(s)
                    actual = result(est)["wet"]
                    num = sum(actual[k] == v for k, v in truth["wet"].items())
                    bins[num] += 1
                    rates["tests"] += 1
                    rates["right four wet blocks"] += int(
                        set(np.where(np.isin(est, AIR))[0])
                        == set(np.where(np.isin(target, AIR))[0])
                    )
                    rates["correct missing only"] += int(
                        remaining == set(range(40)) - set(est)
                    )
                    overall = int((est == target).sum())
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            adjusted = refine(s, est)
                        refined = int(truth == result(adjusted))
                    except AssertionError:
                        refined = -1
                    rates["after visual observations"] += int(refined == 1)
                    print(lo, hi, variant, z, sign, overall, num, refined)
                    if num == 5:
                        print("full solution from registration", actual)
                    if (lo, hi, variant, z, sign) == (0.7, 3, "signed", 16, "positive"):
                        print(
                            "primary",
                            actual,
                            result(adjusted),
                            "full",
                            int((adjusted == target).sum()),
                        )
    print("register", truth)
    print("number of correct requested rows, automatic", sorted(bins.items()))
    print(dict(rates))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
