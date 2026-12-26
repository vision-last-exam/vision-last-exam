from pathlib import Path
import numpy as np,cv2
from PIL import Image
root=Path('../rgbd_dataset_freiburg1_desk');rgb=sorted((root/'rgb').glob('*.png'));depth=sorted((root/'depth').glob('*.png'));poses=np.loadtxt(root/'groundtruth.txt');dt=np.array([float(x.stem) for x in depth])
K=np.array([[517.3,0,318.6],[0,516.5,255.3],[0,0,1.]]);D=np.array([.2624,-.9531,-.0054,.0026,1.1633])
def rot(q):
 x,y,z,w=q/np.linalg.norm(q)
 return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def frame(i):
 t=float(rgb[i].stem);p=poses[np.argmin(abs(poses[:,0]-t))];j=np.argmin(abs(dt-t))
 return np.array(Image.open(rgb[i]).convert('RGB')),np.array(Image.open(depth[j]))/5000.,rot(p[4:]),p[1:4],{'rgb':rgb[i].name,'depth':depth[j].name,'pose':p.tolist(),'rgb_depth_dt':float(abs(dt[j]-t)),'pose_dt':float(abs(p[0]-t))}
def project(xyz):return cv2.projectPoints(np.asarray(xyz,dtype=float).reshape(-1,3),np.zeros(3),np.zeros(3),K,D)[0].reshape(-1,2)
def ray(p):
 a=cv2.undistortPoints(np.asarray(p,dtype=float).reshape(-1,1,2),K,D).reshape(-1,2);return np.c_[a,np.ones(len(a))]
def relative(a,b):return b[2].T@a[2],b[2].T@(a[3]-b[3])
def reproj(p,z,a,b):
 R,t=relative(a,b);xyz=(ray(p)*np.asarray(z).reshape(-1,1))@R.T+t;return project(xyz),xyz[:,2]
