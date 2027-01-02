"""Run at the task root. The tables include all matches in both views."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path("solution").resolve()))
from solve import (
    basis,
    imagepos,
    dirvec,
    first,
    sky,
    prepare_images,
    cv,
    np,
    json,
    least_squares,
    Rot,
    cKDTree,
)

base = Path("environment/assets")
info = json.loads((base / "survey.json").read_text())
site = np.array(json.loads(Path("tests/gt.json").read_text())["station"])
F = info["images"]
photos = [cv.imread(str(base / f["filename"])) for f in F]
P, m = prepare_images(info, photos)
A, X = P
t, z, d, idx = first(X, A)
S = sky(X)
p = np.r_[-t.imag / 32000, t.real / 32000, np.angle(z), 32000.0, 3.0, 0.0, 0.0]
for limit in (12.0, 8.0, 5.0, 3.0):
    selected = d < limit

    def fun(p):
        return np.r_[
            (imagepos(p, S[selected]) - [2784, 1856] - A[idx[selected]]).ravel(),
            (p[4] - 3),
            p[5:] * 120,
        ]

    p = least_squares(fun, p, loss="soft_l1").x
    d, idx = cKDTree(A).query(imagepos(p, S) - [2784, 1856])
uv = np.vstack([dirvec(p, np.array([m[0] + [2784, 1856]]))[0], sky(m[1])[0]])
frame = np.stack([np.array(f["from_inertial"]) for f in F])
M = np.stack([np.array(f["moon"]) @ r.T for f, r in zip(F, frame)])
absolute = np.array(info["anchor"])
W = basis(absolute)


def horizon(v, mesh=36000):
    trial = (
        Rot.from_rotvec(
            np.arange(mesh)[:, None] * 2 * np.pi / mesh * np.array([0.0, 0.0, 1.0])
        ).as_matrix()
        @ W
    )
    coords = uv @ basis(v).T
    vec = np.einsum("sjk,jlk->sjl", coords @ trial, frame)
    projected = M - vec * (vec * M).sum(-1, keepdims=True)
    r = np.linalg.norm(projected, axis=2)
    surf = projected + vec * np.sqrt(np.maximum(6371**2 - r**2, 0))[:, :, None]
    valid = np.where(r.max(1) < 6371)[0]
    miss = np.linalg.norm(surf[:, 0] - surf[:, 1], axis=1)
    separate = np.linalg.norm(surf - site, axis=2)
    h = [int((rr < 6371).sum()) for rr in r.T]
    solo = [
        float(np.median(s[r0 < 6371])) if n > 0 else None
        for s, r0, n in zip(separate.T, r.T, h)
    ]
    return h, solo, valid, miss, r, surf


def rivals():
    rows = []
    for j, i in enumerate(np.flatnonzero(d < 3)):
        h, solo, b, miss, r, surf = horizon(S[i])
        best = b[miss[b].argmin()] if len(b) else None
        q = None if best is None else float(miss[best])
        rows.append(
            dict(
                index=j + 1,
                sensor1=(A[idx[i]] + F[0]["principal"]).round(1).tolist(),
                sensor2=(X[i] + F[1]["principal"]).round(1).tolist(),
                starResidual=float(d[i]),
                one=h,
                median=solo,
                both=len(b),
                nearest=q,
                ray_excess=float(np.min(np.max(r, axis=1)) - 6371),
            )
        )
    return rows


if __name__ == "__main__":
    print("Moon centres", np.array(m) + np.array([f["principal"] for f in F]))
    for row in rivals():
        print(json.dumps(row))
