from pathlib import Path
import json
root = Path(__file__).resolve().parents[1]
assets = root/'environment/assets'
"""Make a series of projected caliper scales at four times output resolution."""
import random
from PIL import Image, ImageDraw, ImageFont

rng = random.Random(1456)
truth = []
for group in range(4):
    bias = rng.choice([-4, -3, -2, 2, 3, 4])
    values = rng.sample(range(24, 293), 5)
    truth.append(values)
    for j, actual in enumerate([0] + values):
        im = Image.new('RGB', (5120, 1280), '#1a3041')
        d = ImageDraw.Draw(im)
        font = ImageFont.truetype('DejaVuSans.ttf', 68)
        pitch = rng.uniform(30, 33)
        origin = rng.uniform(66, 95)
        shear = rng.uniform(-.45,.45)

        def xy(x,y):
            return (round(4*(x+shear*(y-160))),4*y)

        def rect(x,y,w,h,color):
            d.polygon([xy(x,y),xy(x+w,y),xy(x+w,y+h),xy(x,y+h)],color)

        def tick(x,y,z):
            d.line([xy(x,y),xy(x,z)],fill='#101e2b',width=8)

        rect(-100,36,1500,122,'#d7e2e5')
        for n in range(-1,35):
            x = origin+n*pitch
            tick(x,158,92 if n%5==0 else 118)
            if n%5==0:
                d.text(xy(x,71),str(n),font=font,anchor='mm',fill='#183448')
        start = origin+(actual+bias)*pitch/20
        rect(start-25,162,19*pitch+50,126,'#f2d99f')
        for n in range(21):
            x = start+n*pitch*.95
            tick(x,162,225 if n%5==0 else 203)
            if n%5==0:
                d.text(xy(x,246),str(n),font=font,anchor='mm',fill='#453223')
        im.resize((1280,320),Image.Resampling.LANCZOS).save(assets/f'jaw{group}_{j}.png')

(root/'tests/gt.json').write_text(json.dumps(truth,indent=2)+'\n')
