from PIL import Image, ImageDraw
from pathlib import Path
import numpy as np
import json

root = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(765)
angles = rng.uniform(-180,180,8)
truth = []
for t in range(49):
    if t:
        if (t-1)%12 == 0:
            links = rng.permutation(4)
            ratios = rng.permutation([-1.5,-.75,.5,1.25])
            truth.append([[int(j+1),float(k)] for j,k in zip(links,ratios)])
        delta = rng.uniform(-69,69,4)
        angles += np.r_[delta,delta[links]*ratios]
    image = Image.new("RGB",(960,480),"#152232")
    d = ImageDraw.Draw(image)
    for i,angle in enumerate(angles):
        x,y = 120+240*(i%4),120+240*(i//4)
        def point(r,offset):
            a = np.deg2rad(angle+offset)
            return round(x+r*np.cos(a)),round(y+r*np.sin(a))
        teeth = [point(r,15*j+h) for j in range(24)
                 for r,h in [(88,0),(99,3),(99,8),(88,11)]]
        d.polygon(teeth,"#97a9b2")
        for radius,color in [(79,"#354960"),(35,"#97a9b2"),(16,"#172331")]:
            d.ellipse((x-radius,y-radius,x+radius,y+radius),color)
        for k in range(6):
            d.line([point(33,k*60),point(80,k*60)],"#97a9b2",10)
        u,v = point(65,0)
        d.ellipse((u-5,v-5,u+5,v+5),"#ffae26")
        # Fixed inspection guards intermittently hide each index.
        guard = (i*47+19)%360
        d.pieslice((x-106,y-106,x+106,y+106),guard,guard+64,"#22334a")
    image.save(root/"environment/assets"/f"frame{t:02}.png")
(root/"tests/gt.json").write_text(json.dumps(truth,indent=2)+"\n")
