import numpy as np
from recover import XY
def trace(data,legal):
    truth=np.array([sorted(data['loads'])]+[sorted([at[i] for i in data['loads']]) for at in data['stops']])
    modes,A,B,perm=legal
    idx=[modes.index(tuple(sorted([((x,y),s) for x,y,s in step]))) for step in data['strokes']]
    arc=np.array([A[k,truth[i]].sum(axis=0) for i,k in enumerate(idx)])
    mom=XY[truth].sum(axis=1)
    return truth,idx,arc,mom

def alternate_path(data,legal):
    modes,A,B,perm=legal
    truth,idx,arc,mom=trace(data,legal)
    # Keep all exact continuous motion, allow different commands.
    inv=perm.argsort(axis=1)
    groups,classes=np.unique(A,axis=0,return_inverse=True)
    classes=classes.ravel()
    def propagate(di,origin):
        states={tuple(truth[origin]):[]}
        for k in range(origin,12,di):
            step=min(k,k+di)
            target=arc[step]+mom[k]-mom[step]
            nxt={}
            for key,path in states.items():
                cmds=np.where((groups[:,key].sum(axis=1)==target).all(axis=1)[classes])[0]
                p=perm if di>0 else inv
                end=p[cmds[:,None],key]
                ok=(XY[end].sum(axis=1)==mom[k+di]).all(axis=1)
                for q,r in zip(end[ok],cmds[ok]):
                    nxt[tuple(sorted(q))]=path+[int(r)]
            states=nxt
            if len(states)>80000:
                print('ablation control stopped at memory limit')
                return {}
        return states
    left=propagate(1,0)
    right=propagate(-1,24)
    inter=sorted((set(left)&set(right))-{tuple(truth[12])})
    print('no lid observations, fixed end sets',len(left),len(right),'alternatives',len(inter))
    if inter:
        rival=inter[0]
        alt=left[rival]+right[rival][::-1]
        state=truth[0]
        for j,r in enumerate(alt):
            assert np.all(A[r,state].sum(axis=0)==arc[j])
            state=perm[r,state]
            assert np.all(XY[state].sum(axis=0)==mom[j+1])
            if j==11:assert tuple(sorted(state))==rival
        print('alternative exact same motion',np.array(rival)+1,alt)
        return alt
