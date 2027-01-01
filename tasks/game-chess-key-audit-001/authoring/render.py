#!/usr/bin/env python3
"""Build two-by-two plates from the public-domain facsimile using PyMuPDF."""
import hashlib
from pathlib import Path
import sys
import fitz

HASH = '9830c8e48b7be9a866301b43b5ac167a94a9ae7137edeb0c2c4e5e979b5ef46a'
# The source pages have unequal gutter widths. Centres and tops at 940 px full height.
CROPS = {
    35:(245,282), 37:(253,349), 38:(313,345), 39:(214,298), 40:(379,289),
    42:(390,286), 43:(275,339), 44:(322,335), 45:(247,337), 48:(330,338),
    49:(259,358), 50:(325,349), 51:(218,286), 66:(361,279), 67:(202,292),
    68:(380,296), 69:(209,296), 70:(378,290), 71:(210,300), 72:(376,287)
}
ORDER = [[67,40,51,39], [43,72,37,50], [70,48,42,69], [38,66,45,68], [44,35,71,49]]
KEYS = [(86,252,122,870,1093), (87,16,105,650,1105), (88,224,118,848,1085)]


def render(pdf, out):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == HASH
    assert sorted(n for plate in ORDER for n in plate) == sorted(CROPS)
    out.mkdir(exist_ok=True,parents=True)
    source = fitz.open(pdf)
    for page, problems in enumerate(ORDER, 1):
        sheet = fitz.open()
        dst = sheet.new_page(width=1048,height=1548)
        for i,n in enumerate(problems):
            cx, top = CROPS[n]
            x, y = 530*(i%2), 780*(i//2)
            source_page = n+3
            s = source[source_page].rect.height/940
            clip = fitz.Rect(cx-194,top-177,cx+194,top+398)*s
            dst.show_pdf_page(fitz.Rect(x,y,x+518,y+768),source,source_page,clip=clip)
        dst.get_pixmap().save(out/f'plate-{page}.png')
    for i,(num,x0,y0,x1,y1) in enumerate(KEYS,1):
        src = source[num-1]
        scale = 1420/src.rect.height
        clip = fitz.Rect(x0,y0,x1,y1)/scale
        src.get_pixmap(matrix=fitz.Matrix(scale,scale), clip=clip).save(out/f'key-{i}.png')


if __name__=='__main__':
    render(Path(sys.argv[1]),Path(sys.argv[2]))
