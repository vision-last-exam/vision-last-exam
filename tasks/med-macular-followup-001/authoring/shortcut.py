"""Simple matching baselines. Run from scratch with the same assets argument."""
from residual import c, np, cf, blur, P, json, sys


def baselines(f, os):

    def method(which):
        det = c.SIFT_create(nfeatures=5000, contrastThreshold=0.015) if which == 'SIFT' else c.ORB_create(nfeatures=6000, fastThreshold=7)
        m = c.BFMatcher(c.NORM_L2 if which == 'SIFT' else c.NORM_HAMMING)
        pts, g = det.detectAndCompute(f, None)
        out = {}
        for i, o in os.items():
            po, h = det.detectAndCompute(o, None)
            if h is None:
                continue
            matches = m.knnMatch(h, g, k=2)
            for t in (0.72, 0.82, 0.9):
                good = [x for x, y in matches if x.distance < t * y.distance]
                v = 0
                if len(good) >= 3:
                    _, mask = c.estimateAffinePartial2D(np.float32([po[x.queryIdx].pt for x in good]), np.float32([pts[x.trainIdx].pt for x in good]), ransacReprojThreshold=5)
                    if mask is not None:
                        v = int(mask.sum())
                out.setdefault(which + str(t), {})[i] = v
        return out

    def simple(p):
        k, o = p
        out = {}
        for s in (0.8, 1.0, 1.2, 1.4, 1.6):
            a = c.resize(f, None, fx=0.25, fy=0.25, interpolation=c.INTER_AREA)
            b = c.resize(o, None, fx=s * 0.25, fy=s * 0.25, interpolation=c.INTER_AREA)
            for n, x, y in [('gray', a, b), ('hp', a.astype('float32') - blur(a, 3), b.astype('float32') - blur(b, 3))]:
                out[n] = max(out.get(n, -1), float(c.matchTemplate(x, y, c.TM_CCOEFF_NORMED).max()))
        return (k, out)
    y = method('ORB') | method('SIFT')
    with cf.ThreadPoolExecutor(4) as ex:
        for k, d in ex.map(simple, os.items()):
            for v, s in d.items():
                y.setdefault(v, {})[k] = round(s, 5)
    return {k: dict(sorted(r.items(), key=lambda x: -x[1])) for k, r in y.items()}


d = P(sys.argv[1])
a = c.imread(str(d / 'dye_A.png'), 0)
os = {p.stem[-2:]: c.imread(str(p), 0) for p in sorted(d.glob('field_*.png'))}
r = baselines(a, os)
P('simple.json').write_text(json.dumps(r))
print({k: [i for i, s in b.items() if s == max(b.values())] for k, b in r.items()})
