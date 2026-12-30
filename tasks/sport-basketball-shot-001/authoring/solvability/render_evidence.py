from PIL import Image,ImageDraw
from pathlib import Path
import json
p=Path(__file__).parent;tr=json.load(open(p/'measured_tracks.json'));rims=[(285,124),(218,145),(285,124),(260,97),(262,176),(263,176)]
canvas=Image.new('RGB',(960,1080),'white');d=ImageDraw.Draw(canvas)
for si,track in enumerate(tr):
 t=track[-1][0];n=round(t*60)
 im=Image.open(p/f'input_frames/{n:04d}.png').resize((480,270));di=ImageDraw.Draw(im)
 for _,x,y,_ in track:di.ellipse((x-1,y-1,x+1,y+1),fill='red')
 x,y=rims[si];di.line((x-15,y,x+15,y),fill='lime',width=1);di.line((x,y-6,x,y+6),fill='lime',width=1)
 crop=im.crop((120,0,360,210)).resize((480,360));canvas.paste(crop,((si%2)*480,(si//2)*360));d.text(((si%2)*480+4,(si//2)*360+4),f'Shot {si+1}: tracked input pixels; green = approximate rim row',fill='yellow')
canvas.save(p/'input_geometry.jpg')
