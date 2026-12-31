"""Conditional leave-one-circle and leave-one-transect diagnostics."""
from rivals import s, np, Path, sys, json, target, forced


def test(directory, fit):
    y, r = s.load(directory)
    g = fit["geometry"]
    geom = (g["traces_per_cm"], g["centre_column"], g["centre_y_cm"], g["radial_bias_cm"])
    phases = np.rint(np.array(g["starting_deg"]) * s.N / 360).astype(int)
    y, z = s.features(y, r, g["timing_offset"], 50, 350, 5, False)
    turns = np.stack([u[np.rint(s.ANG*p/s.N).astype(int)] for u,p in zip(z,g["periods"])])
    single = s.similarities(y, turns, geom, 7)[s.R, phases]
    # Undo the common normalisation so each subset uses its own coverage.
    heights = geom[2]+(s.RADII+geom[3])[:, None]*np.sin(s.PHI)
    w = (np.exp(-.5*((heights[:,:,None]-s.GRID)/7)**2).astype("f") *
         s.RADII[:,None,None]).sum(1)
    raw = single * s.normalisation(w)
    ref = np.array(fit["y_cm"])
    def evaluate(a):
        scores = []
        for i in s.L:
            val, p = forced(a, i)
            scores.append((val, int(i+1), p))
        scores.sort(key=lambda r: -r[0])
        top, second = scores[:2]
        return dict(line=top[1], next=second[1], gap=top[0]-second[0],
                    y_cm=s.GRID[top[2]].tolist(),
                    same_as_full=int(sum(s.GRID[top[2]] == ref)))
    def subset(mask):
        return evaluate(raw[mask].sum(0)/s.normalisation(w[mask]))
    base = subset(s.R>=0)
    assert base["line"] == fit["line"] and base["same_as_full"] == 22
    result = dict(full=base,
                  omit_radius={str(r):subset(s.RADII!=r) for r in s.RADII},
                  only_radius={str(r):subset(s.RADII==r) for r in s.RADII},
                  omit_line={},two_omissions=[])
    for i in s.L:
        a = single.sum(0)
        a[i] = 0
        result["omit_line"][str(i+1)] = evaluate(a)
    for i in s.R:
        for j in s.R:
            if i < j:
                result["two_omissions"].append(dict(omitted=s.RADII[[i,j]].tolist(),
                                                    **subset((s.R!=i)&(s.R!=j))))
    return result


if __name__ == "__main__":
    data = test(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()))
    Path(sys.argv[3]).write_text(json.dumps(data, indent=2)+"\n", encoding="utf8")
