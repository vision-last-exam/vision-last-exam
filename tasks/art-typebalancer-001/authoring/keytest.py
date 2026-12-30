"""Off-the-shelf one-to-one matching via canonical classroom chart."""
from checks import np,cv2,cdist,linear_sum_assignment,Path,census,solve,sys
from PIL import Image
import json

def features(crops):
    # Normalized ink with three scales of oriented gradients
    out=[]
    for x in crops:
        im=cv2.resize(x.astype('f'),(48,48),interpolation=cv2.INTER_AREA)
        f=[im.ravel()/(1e-9+np.linalg.norm(im))]
        for level in (4,6,8):
            gy,gx=np.gradient(cv2.GaussianBlur(im,(3,3),.78))
            ang=np.arctan2(gy,gx)*9/np.pi%9
            delta=abs(np.arange(9)-ang[:,:,None])
            bins=np.hypot(gx,gy)[:,:,None]*np.maximum(0,1-np.minimum(delta,9-delta))
            v=bins.reshape(level,48//level,level,48//level,9).sum((1,3)).ravel()
            f.append(v/(np.linalg.norm(v)+1e-9))
        out.append(np.concatenate(f))
    return np.stack(out)

def keytest(p):
    data=json.loads((p/'ledger.json').read_text())
    cols=data['cols']
    roster=(p/'repertoire.txt').read_text().split()
    n=len(roster)
    old,brush,d,m=census(p,cols=cols)
    specimens=1-np.array(Image.open(p/'specimen.png')).reshape(-1,90,12,2,90).transpose(0,2,3,1,4).reshape(-1,2,90,90)[:,:,5:-5,5:-5]/255
    vals=[]
    for k,g in enumerate((old,brush)):
        c=cdist(features(g),features(specimens[:,k]),'cosine')
        _,q=linear_sum_assignment(c)
        vals.append(q)
    a,b=vals
    readings=[{t[k]:i for i,t in enumerate(roster)} for k in range(2)]
    e=data['entries']
    seq=sorted(e,key=lambda t:((t['pocket']-data['front'])%36,t['x']))
    x=np.array([readings[0][t['old']] for t in seq])
    y=np.array([readings[1][t['brush']] for t in e])
    guess=np.argsort(b)[a]
    exact=np.argsort(y)[x]
    print('canonical global shape, n / old / brush / joins / masses',n,sum(x==a),sum(y==b),sum(guess==exact),sum(m[guess].round()==m[exact].round()))
    print('candidate settings',solve(m.round()[guess].reshape(36,cols),d.argmax(0))[0])
if __name__=='__main__':keytest(Path(sys.argv[1]))
