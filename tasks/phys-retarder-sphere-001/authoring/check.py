"""After solving, validate against the sealed independent Jones log."""
from pathlib import Path
import sys, json
import numpy as np
from itertools import combinations
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
import read, optics, bench

def nearest_heuristic(strokes,q):
    poses=Rotation.from_rotvec(strokes).as_matrix()
    history=[np.eye(3)]
    for m in poses: history.append(m@history[-1])
    h=np.array(history)
    # Compare the last sign map to the Q signs of every sound exposure.
    near=(np.sign(q[:-1,:,0])@np.sign(q[-1,:,0])).argmax()+12
    t=np.arange(12)
    new=np.linalg.norm(h[near-t]-h[40-t],axis=(1,2))
    old=np.linalg.norm(h[near-t]-h[39-t],axis=(1,2))
    return near,np.sort(np.argsort(old-new,kind='stable')[:3]+1).tolist()

def check(root):
    raw=json.loads((root/'build.json').read_text())
    resp=bench.record(raw)
    angles=optics.rays@bench.rays.T
    order=angles.argmax(axis=1)
    assert angles.max(axis=1).min()>.999999999
    resp=resp[:,order,:]
    for radius in [.125,.105,.145]:
        print('Camera radius',radius)
        pulses,data,scores=read.read(root/'dome.mp4',radius)
        assert np.allclose(pulses,np.array(bench.poles)[raw['pulses']]*.4*np.pi)
        print('maximum Jones projection residual',2*abs(resp-data).max())
        assert 2*abs(resp-data).max()<.10
        path=optics.inside(pulses)
        inferred=optics.identify(data[:-1],path[:-1])
        assert inferred[0]==raw['delay']
        options,sign=optics.trials(inferred,path)
        observed=data[-1,:,0]<.5
        loss=(sign!=observed).sum(axis=1)
        assert (loss==0).sum()==1
        result=options[loss.argmin()].tolist()
        assert result==raw['stalled']
        print('Winner',result,'nearest mismatch',np.sort(loss)[1])
        if radius!=.125: continue
        print('Nearest sign map and heuristic triple',nearest_heuristic(pulses,2*data-1))
        idx=np.argmin(np.where(loss>0,loss,61))
        dif=np.where(sign[idx]!=observed)[0]
        print('Closest by lex tie break',options[idx],'nearest ties',np.sum(loss==len(dif)))
        # Choose the most front-facing contradiction in any camera.
        j=dif[np.argmax(np.abs(optics.rays[dif]).max(axis=1))]
        y,x=list(read.glass())[j]
        print('Example',j,optics.rays[j],np.mean(x),np.mean(y),'measured Q',data[-1,j,0]*2-1)
        assert np.all(scores.mean(axis=1).max(axis=1)>.5)
        print('Halfway pole-antipole score gap max',abs(scores[:,2,:]-scores[:,2,np.argmin(optics.poles@optics.poles.T,axis=1)]).max())
        print('Minimum offset margins',np.diff(np.sort(scores.mean(axis=1),axis=1)[:,-2:]).min())
        # Independently recompute all final patterns by Jones propagation.
        raw2=dict(raw)
        for subset,pattern in zip(options,sign):
            raw2['stalled']=subset
            actual=bench.record(raw2)[-1,order,0]<.5
            assert np.array_equal(pattern,actual)
        print('Jones predictions verified',len(sign))
if __name__=='__main__': check(Path(sys.argv[1]))
