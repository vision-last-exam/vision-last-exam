"""Independent adjacent-transect agreement for fitted and competing maps."""
from rivals import np, s, Path, sys, json
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist


def continuity(straight, maps):
    windows = [(50,350), (50,510), (50,250), (250,510)]
    rows = []
    smoothed = gaussian_filter(straight, (0,5,1.5))
    for lo,hi in windows:
        raw = smoothed[:,:,lo:hi:4]
        vectors = s.unit(raw - np.median(raw,axis=1,keepdims=True))
        vectors = vectors.reshape(len(s.L),-1)
        sim = 1-cdist(vectors-vectors.mean(axis=0),vectors-vectors.mean(axis=0),"cosine")
        for case in maps:
            p = np.argsort(case["best"]["y_cm"])
            values = sim[p[:-1],p[1:]][np.diff(s.GRID)==15]
            rows.append(dict(window=[lo,hi], line=case["line"], mean=float(values.mean()),
                             by_edge=values.tolist()))
    return rows


if __name__=='__main__':
    a,_=s.load(Path(sys.argv[1]))
    rivals=json.loads(Path(sys.argv[2]).read_bytes())
    result=continuity(a,rivals)
    for lo,hi in sorted(set(tuple(r["window"]) for r in result)):
        cases=sorted([r for r in result if r["window"]==[lo,hi]],key=lambda r:-r["mean"])
        print(lo,hi,[(r["line"],round(r["mean"],5))for r in cases[:5]],flush=True)
    Path(sys.argv[3]).write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
