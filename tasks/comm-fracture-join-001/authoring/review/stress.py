"""Sensitivity summary. Run next to joint.py. Only X and upright F are read."""
from joint import *
def test():
    X=read("X");F=np.rot90(read("F")).copy()
    rows=[]
    for t in [100,120,140,160,180]:
        a=body(X,t);b=body(F,t)
        u=len(a)-1-a[::-1].argmax(0)
        v=b.argmax(0)
        last=len(b)-1-b[::-1].argmax(0)
        f=np.flatnonzero(b.any(0))
        for scale in [.95,1.,1.05]:
            for limit in [0,3]:
                for lo,hi in [(40,85),(86,180),(40,180)]:
                    i=np.arange(lo,hi+1)
                    z=(i-i.mean())*scale
                    q=dict(gray=t,scale=scale,limit=limit,segment=[lo,hi],
                           right_bottom=int(last[282]),max_bottom=int(last[265:301].max()))
                    for k,o in [('left',103),('right',283)]:
                        options=[]
                        for shift in range(-10,11):
                            coords=o+shift+(np.array([40,180])-100)*scale
                            if coords[0]<f[0] or coords[1]>f[-1]:continue
                            x=o+shift+(i-100)*scale
                            gap=scale*u[i]-np.interp(x,np.arange(len(v)),v)
                            gap-=gap.mean()
                            lim=np.tan(np.deg2rad(limit))
                            slope=np.clip((z@gap)/(z@z),-lim,lim)
                            err=float(np.sqrt(((gap-slope*z)**2).mean()))
                            options.append((round(err,5),shift))
                        q[k],q[k+'_shift']=min(options)
                    rows.append(q)
    return rows
if __name__=='__main__': print(json.dumps(test(),indent=1))
