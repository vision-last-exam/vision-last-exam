from pathlib import Path
import json
root = Path(__file__).resolve().parents[1]
assets = root/'environment/assets'
from PIL import Image, ImageDraw
import random

rng = random.Random(7613)
palette = ['#191b22','#80462a','#dc2837','#f87814','#f4ce32','#288353',
           '#2467bc','#8b48ae','#82868c','#eff3f4','#c49a4e','#c0cbd4']
truth = []
for index in range(6):
    rows = []
    for row in range(4):
        code = [rng.randrange(1,10),rng.randrange(10),rng.randrange(10),
                rng.randrange(6),rng.choice([10,11])]
        truth.append([(100*code[0]+10*code[1]+code[2])*10**code[3],
                      5 if code[4]==10 else 10])
        if rng.randrange(2):
            code.reverse()
        rows.append((code,rng.sample(range(5),4),rng.randint(-48,48)))
    for view in range(2):
        im = Image.new('RGB',(900,640),'#172938')
        d = ImageDraw.Draw(im)
        for k,c in enumerate(palette):
            d.rounded_rectangle((42+k*69,22,95+k*69,64),6,c)
        for row,(code,masks,offset) in enumerate(rows):
            x,y = 450+offset,150+row*134
            d.line((0,y,900,y),'#aeb7bc',10)
            d.rounded_rectangle((x-260,y-46,x+260,y+46),42,'#ddc29b')
            for a in [-200,200]:
                d.rounded_rectangle((x+a-35,y-53,x+a+35,y+53),24,'#ddc29b')
            for k,c in enumerate(code):
                u = x+(k-2)*85
                d.rectangle((u-14,y-45,u+14,y+45),palette[c])
            for k in masks[view*2:view*2+2]:
                u = x+(k-2)*85
                d.rounded_rectangle((u-24,y-61,u+24,y+61),6,'#384c62')
                d.ellipse((u-6,y-55,u+6,y-43),'#8fa3b7')
        # Different colour casts on the two exposures, including the key.
        im = Image.merge('RGB',[ch.point(lambda v:v*gain+3)
                         for ch,gain in zip(im.split(),[rng.uniform(.7,.99) for _ in range(3)])])
        im.save(assets/f'rack{index}_{view}.png')

(root/'tests/gt.json').write_text(json.dumps(truth,indent=2)+'\n')
