"""Export the unmarked source strips for visual inspection."""
from pathlib import Path
import sys
from PIL import Image

source,out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
bounds={'A5':(1924,2101),'B7':(409,577),'A6':(403,788),'B5':(198,257)}
for label,(top,bottom) in bounds.items():
    with Image.open(source/(label+'.webp')) as image:
        image.crop((0,top,image.width,bottom)).save(out/(label+'.png'))
