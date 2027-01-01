from pathlib import Path
import cv2,sys,json
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
c=cv2.VideoCapture(str(src));i=0;n=0
while True:
 ok,im=c.read()
 if not ok:break
 if i%4==0:
  im=cv2.resize(im,(480,360));cv2.imwrite(str(out/f'f_{i//4}.jpg'),im);n+=1
 i+=1
(out/'decode.json').write_text(json.dumps({'source':str(src),'decoded_frames':i,'saved':n,'sampling':'every fourth decoded frame at 20fps; no approximate seeks'},indent=2))
