"""Independent camera reconstruction. See visual.md for naming procedure."""
from read import *
import json,sys

def sheet(tiles,order,filename,ncols,side=None):
    blocks=tiles[order]
    if side:
        blocks=[cv2.resize(b,(side,side),interpolation=cv2.INTER_AREA) for b in blocks]
    rows=[np.hstack(blocks[k:k+ncols]) for k in range(0,len(order),ncols)]
    cv2.imwrite(str(filename),np.vstack(rows)[:,:,::-1])

def solve_cast(workspace,atlas=None,discover=False):
    old,new,h,m=decode(workspace/'rehearsal.mp4')
    if atlas:
        atlas.mkdir(exist_ok=True,parents=True)
    if not discover:
        names=json.loads(Path(__file__).with_name('visual.json').read_text())
    results=[]
    for side,tiles in enumerate((old,new)):
        gs,priors=[],[]
        for i in (2*side,2*side+1):
            g=graph(similarities(tiles,i))
            if discover:
                inds=seeds(g)[:128]
                sheet(patch(tiles,i%2),inds,atlas/f'samples{i}.png',16)
                (atlas/f'indices{i}.json').write_text(json.dumps(inds.tolist()))
                continue
            labels=names[str(i)]
            obs=[(j,k) for k,name in enumerate(sorted(labels)) for j in labels[name]]
            assert len(labels)==32 and len(set(j for j,k in obs))==len(obs)
            if atlas:
                order=[j for j,_ in obs[:128]]
                order.extend([order[-1]]*((-len(order))%16))
                sheet(patch(tiles,i%2),order,atlas/f'anchors{i}.png',16)
            gs.append(g)
            priors.append(solve(g,obs))
        if discover:continue
        assignment,score=joint(gs,priors)
        for j,y in enumerate(assignment):
            i=2*side+j
            support=gs[j]@(y[:,None]==np.arange(32))
            row=np.arange(len(y))
            actual=support[row,y]
            support[row,y]=-1
            margin=actual-support.max(1)
            print('View',i,'independent differences',sum(priors[j][1].argmax(1)!=y),
                  'neighbour dissent',sum(margin<0),flush=True)
            if atlas:
                order=np.lexsort((margin,y))
                sheet(patch(tiles,i%2),order,atlas/f'sorted{i}.png',32)
                sheet(patch(tiles,i%2),order,atlas/f'overview{i}.jpg',32,52)
                # Weakest support at left in each motif's row.
                (atlas/f'locations{i}.json').write_text(json.dumps(order.tolist()))
        pair=32*assignment[0]+assignment[1]
        assert len(np.unique(pair))==1024
        if atlas:
            np.save(atlas/f'cost{side}.npy',-score)
        results.append(pair)
    if discover:return
    # The potential energy of the elevated puppets at each boundary, in units
    # of one washer weight times one lift. The drive must supply its difference.
    masses=np.empty_like(m)
    masses[results[1]]=2+m
    energy=masses[results[0]]@h
    demands=np.abs(np.diff(energy))
    peak=int(demands.max())
    if atlas:
        np.savez(atlas/'observations.npz',h=h,m=m,old=results[0],new=results[1])
    solution={'peak':peak,'strokes':(np.flatnonzero(demands==peak)+1).tolist()}
    (workspace/'answer.json').write_text(json.dumps(solution)+'\n')

if __name__=='__main__':
    solve_cast(Path(os.getenv('VLE_WORKSPACE_DIR','/workspace')),
               Path(sys.argv[1]) if len(sys.argv)>1 else None,'--samples' in sys.argv)
