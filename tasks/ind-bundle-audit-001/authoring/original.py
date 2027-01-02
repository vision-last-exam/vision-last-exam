import cv2 as c
c.setNumThreads(1)
v=c.VideoCapture('49.mp4',c.CAP_FFMPEG,[c.CAP_PROP_N_THREADS,1])
for i,top,left in [(6615,172,168),(6892,211,168),(6230,170,168)]:
 v.set(1,i);ok,x=v.read();assert ok
 a=x[top:top+200,left:left+288]
 c.imwrite(str(i)+'.png',a)
 c.imwrite(str(i)+'.jpg',c.resize(a,None,fx=2,fy=2,interpolation=c.INTER_CUBIC))
