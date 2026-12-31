"""Refit the phase path and full calibration grid for each forced line."""
from rivals import np, s, forced, angular, record, target, json, Path, sys
import time

def run(directory, fit, challengers, output):
    tic=time.perf_counter()
    y,r=s.load(directory)
    g=fit['geometry']
    y,z=s.features(y,r,g['timing_offset'],50,350,5,False)
    turns=np.stack([u[np.rint(s.ANG*p/s.N).astype(int)]for u,p in zip(z,g['periods'])])
    edge=s.neighbours(turns,.4)
    paths=[]
    unconstrained=s.assign
    for row in sorted(challengers['results'],key=lambda r:-r['relaxed']['score']):
        line=row['line']
        i=line-1
        seed=row['relaxed']
        path=[seed]
        q=np.rint(np.array(seed['start_deg'])*s.N/360).astype(int)
        def fix(scores):
            matrix=scores.copy()
            matrix[:,target]=-np.inf
            matrix[i,target]=scores[i,target]
            return unconstrained(matrix)
        s.assign=fix
        for _ in range(4):
            geo,count=s.calibrate(y,turns,q,7)
            votes=s.similarities(y,turns,geo,7)
            old=q
            score,q,p=s.orient(votes,edge,q)
            assert p[i]==target
            res=record(score,p,q,geo)
            path.append(res)
            if np.array_equal(old,q):break
        paths.append(dict(line=line,steps=path,best=max(path,key=lambda r:r['score'])))
        print(line,paths[-1]['best']['score'],len(path),time.perf_counter()-tic,flush=True)
        output.write_text(json.dumps(paths,indent=2)+'\n',encoding='utf8')
    s.assign=unconstrained

if __name__=='__main__':
    run(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_bytes()),
        json.loads(Path(sys.argv[3]).read_bytes()),Path(sys.argv[4]))
