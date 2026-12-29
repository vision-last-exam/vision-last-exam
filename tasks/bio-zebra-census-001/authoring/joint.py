from baseline import *
def joint(a,b):
 M=np.full((56,56),-1e6)
 M[:24,:32]=a
 M[24:,32:]=b.T
 M[np.arange(32)+24,np.arange(32)]=0
 x,y=linear_sum_assignment(-M)
 return np.array([y[:24]+1,np.argsort(y)[32:]-23])
if __name__=='__main__':
 t=np.array(list(json.load(open(task/'tests/gt.json')).values()))
 a,b=[np.load('base'+k+'.npy').transpose(2,0,1) for k in 'AB']
 for u,v in zip(a,b):
  guess=joint(u,v);print((guess==t).sum(),np.where(guess!=t)[1]+1)
 print('median', (joint(np.median(a,0),np.median(b,0))==t).sum())
