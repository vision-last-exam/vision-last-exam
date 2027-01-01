"""Native crop positions, and a multiplication check independent of the OCR vocabulary."""

from pathlib import Path
import sys
from PIL import Image
from collections import Counter

root = Path(sys.argv[1])
for name, box in [
    ("work", (1030, 685, 1850, 830)),
    ("table", (1080, 525, 1200, 607)),
    ("table", (1035, 680, 1175, 738)),
]:
    im = Image.open(root / (name + ".png"))
    print(name, box, im.crop(box).convert("L").getextrema())


# Compare the two readings with the endpoints of the actual expansion.
# The first visible term and final two terms are enough. This avoids
# interpreting an over-written numerical coefficient inside the expansion.
def times(f, g):
    z = Counter()
    for u, v in f.items():
        for a, b in g.items():
            z["".join(sorted(u + a))] -= v * b
    return z


upper = times(dict(aae=1, abc=2, be=-2), dict(ae=1, c=1))
lower = times(dict(bbc=1, abe=2, ac=-2), dict(bc=1, e=1))
print("-t psi", dict(upper), "-v omega", dict(lower))
witness = {"bbbcc": -1, "abee": -2, "ace": 2}
assert all(lower[k] == v for k, v in witness.items())
assert not any(upper[k] == v for k, v in witness.items())
# Reconstruct each full brace in a second way by multiplying the
# polynomials from the sheet. Keys are powers, signs are coefficients.
w = {"bb": 1, "aab": -1}
mu = {"aa": 1, "abb": -1}
a = [w, {"aae": 1, "abc": 2, "be": -2}, {"ee": 1, "bcc": -1, "ace": -2}, {"cce": 1}]
b = [mu, {"bbc": 1, "abe": 2, "ac": -2}, {"cc": 1, "aee": -1, "bce": -2}, {"cee": 1}]


def bands(coefs, offset):
    return [
        ([times(coefs[i - 1], {"ce": -1})] if i else []) + [times(t, offset)]
        for i, t in enumerate(coefs)
    ]


U = bands(a, {"ae": 1, "c": 1})
L = bands(b, {"bc": 1, "e": 1})


def found(C):
    pairs = []
    for d in [3, 2, 1, 0]:
        for i, p in enumerate(U[d], 1):
            for k, n in p.items():
                if abs(n) != 1:
                    continue
                for j, p2 in enumerate(C[d], 1):
                    if p2.get(k, 0) == -n:
                        pairs.append([d, i, j, ("+" if n > 0 else "-") + k])
    return pairs


import copy

before = copy.deepcopy(L)
before[1][1] = upper
print("Using literal caption for lower linear term:", found(before))
print("After emendation:", found(L))
# This list is the visual register in the worked solution.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import matched_terms

observed = list(matched_terms(root))
assert all(i in found(L) for i in observed)
print(
    "Other unit-coefficient inverse pairs without matching single marks",
    [i for i in found(L) if i not in observed],
)
print(
    "Single-tally pairs unsupported by literal caption",
    [i for i in observed if i not in found(before)],
)
