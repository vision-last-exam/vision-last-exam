from pathlib import Path
import json
root = Path(__file__).resolve().parents[1]
assets = root/'environment/assets'
import random
from PIL import Image, ImageDraw
import numpy as np

rng = random.Random(5412)
palette = ['#ea6861','#37c2bf','#f4ba50','#9884f1','#f0f2ef']
truth = []
for batch in range(4):
    mass = rng.sample([v for v in range(4,25) if v!=10],4)
    truth.append(mass)
    matrix = []
    for trial in range(6):
        while True:
            distances = [-v for v in rng.sample(range(1,11),2)]+rng.sample(range(1,11),2)
            types = rng.choices(range(5),k=4)
            coeff = [sum(d for d,t in zip(distances,types) if t==i) for i in range(5)]
            if len(set(types))<3 or sum(a*b for a,b in zip(coeff,mass+[10])):
                continue
            if trial<4 and np.linalg.matrix_rank(matrix+[coeff[:4]])!=trial+1:
                continue
            if coeff[:4] not in matrix:
                break
        matrix.append(coeff[:4])
        im = Image.new('RGB',(1100,400),'#132436')
        d = ImageDraw.Draw(im)
        for i,c in enumerate(palette):
            d.rounded_rectangle((392+68*i,28,436+68*i,64),6,c)
        d.polygon([(550,153),(484,352),(616,352)],'#526477')
        d.rounded_rectangle((444,350,656,366),6,'#97aeba')
        d.rounded_rectangle((25,130,1075,162),8,'#adbac3')
        for i in range(-10,11):
            x = 550+i*50
            d.ellipse((x-6,140,x+6,152),'#132436')
        d.ellipse((538,134,562,158),'#f1a35e')
        for dist,t in zip(distances,types):
            x = 550+dist*50
            y = rng.randint(222,309)
            d.line((x,146,x,y),'#bacbd4',3)
            d.rounded_rectangle((x-19,y,x+19,y+43),6,palette[t])
        im.save(assets/f'beam{batch}_{trial}.png')

(root/'tests/gt.json').write_text(json.dumps(truth,indent=2)+'\n')
