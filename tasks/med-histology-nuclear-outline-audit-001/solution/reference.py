import pathlib,sys,json,numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation,binary_erosion,gaussian_filter
def signal(im):
 od=-np.log((im.astype(np.float32)+1)/256)
 # standard H/E optical-density unmix, positive hematoxylin concentration
 H=np.array([.65,.70,.29]);E=np.array([.07,.99,.11]);D=np.stack([H,E],axis=1)
 h=od@np.linalg.pinv(D).T
 return gaussian_filter(h[:,:,0],.8),gaussian_filter(od[:,:,0]+od[:,:,2],.8)
def score(m,h,d):
 inner=binary_erosion(m,iterations=2)
 outer=binary_dilation(m,iterations=2)&~m
 rim=m&~binary_erosion(m,iterations=2)
 boundary=binary_dilation(m,iterations=1)&~binary_erosion(m,iterations=1)
 # independent visible signals: hematoxylin dark interior and color-density edge gradient.
 if inner.sum()<10 or outer.sum()<10:return -1,-1,-1,-1
 g=np.hypot(*np.gradient(d))
 # Two complementary image-only scores: robust chromatic contrast, and
 # contour-normal oriented gradient. Non-normal gradient due adjacent nuclei
 # is not counted as a correct boundary.
 gy,gx=np.gradient(h); sm=gaussian_filter(m.astype(float),1.2);my,mx=np.gradient(sm)
 gn=np.sqrt(my*my+mx*mx)+1e-8
 orient=(gy*my+gx*mx)/gn
 # sum of bounded directional contrast along contour, and robust stain contrast
 c1=float(np.quantile(h[inner],.30)-np.quantile(h[outer],.70))
 c2=float(np.mean(np.clip(orient[boundary],-.12,.20)))
 c3=float(np.mean(h[inner])-np.mean(h[outer]))
 c4=float(g[boundary].mean())
 return c1,c2,c3,c4

root=pathlib.Path(sys.argv[1]); out={}; agree=0
for d in sorted(root.iterdir()):
 if not d.is_dir():continue
 im=np.asarray(Image.open(d/'image.png').convert('RGB'));h,g=signal(im)
 scores=[score(np.asarray(Image.open(d/f'{k}.png'))>0,h,g) for k in 'ABCD']
 v=np.array(scores)
 # Independent rankings from robust chromatic contrast and oriented edge alignment.
 p,q=v[:,:2].argmax(axis=0); agree+=int(p==q)
 out[d.name]='ABCD'[p] if p==q else 'ABCD'[np.argmax(v[:,0]+v[:,1])]
print('Independent ranking agreement',agree,'/',len(out))
pathlib.Path(sys.argv[2]).write_text(json.dumps(out))
