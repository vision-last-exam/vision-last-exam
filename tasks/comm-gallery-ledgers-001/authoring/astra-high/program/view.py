from PIL import Image,ImageOps,ImageDraw
import sys,base64,io,json
n=int(sys.argv[1])
im=Image.open(f'stock_{n:02d}.webp' if n<100 else f'sales_{n:03d}.jpg').convert('RGB')
if n>=100:
 d=ImageDraw.Draw(im)
 for i,y in enumerate(json.load(open('index.json'))[str(n)],1):
  y=round(y*im.height/875)
  d.text((20,y-24),str(i),'red',font_size=48)
  d.line((68,y,145,y),'red',width=4)
if len(sys.argv)>3: im=im.crop(tuple(map(int,sys.argv[3:])))
w=int(sys.argv[2])
im=im.resize((w,round(w*im.height/im.width)),Image.Resampling.LANCZOS)
buf=io.BytesIO();im.save(buf,'JPEG',quality=91)
print(base64.b64encode(buf.getvalue()).decode())
