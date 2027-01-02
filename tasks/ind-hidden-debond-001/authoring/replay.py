"""Verify all 14 million released velocity samples against Open Guided Waves."""
import argparse
import hashlib
import json
from pathlib import Path
import cv2 as cv
import numpy as np

HERE=Path(__file__).resolve().parent
BYTES = 1152+448*483*483*8


def digest(f, n):
    total = hashlib.sha256()
    with f.open('rb') as src:
        while n:
            part=src.read(min(1<<22,n))
            if not part:
                raise ValueError(f"Unexpected end of {f}")
            total.update(part)
            n-=len(part)
    return total.hexdigest()


def check(directory, prefixes=False):
    fields=json.loads((HERE/'source.json').read_text(encoding='utf8'))
    for name, record, key in zip("AB",fields["sources"],("intact","blow")):
        src=directory/key/'first_448.bin' if prefixes else directory/record["file"]
        for label, filename in [('time','time.h5'),('xyz','coordinates.h5')]:
            f=src.with_name(filename)
            assert digest(f,f.stat().st_size)==record[label], str(f)
        assert digest(src,BYTES)==record['first448_with_header'], str(src)

        # These two archived HDF5 files use contiguous little-endian doubles.
        # The prefix hash includes the 1152-byte header which fixes this layout.
        raw=np.memmap(src, mode='r', dtype='<f8', offset=1152, shape=(448,483,483))
        for j in range(14):
            block=raw[32*j:32*(j+1),179:304,179:304]
            q=np.rint(32768+256000*block)
            assert 0<=q.min() and q.max()<65536
            sheet=q.astype('uint16').reshape(4,8,125,125).transpose(0,2,1,3).reshape(500,1000)
            png=HERE.parent/'environment/assets'/f"{name}{j:02d}.png"
            image=cv.imread(str(png),cv.IMREAD_UNCHANGED)
            assert image.dtype==sheet.dtype and np.array_equal(image,sheet), png.name
        print(name, '448 frames checked', 448*125*125, 'samples')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--prefixes',action='store_true',
                        help="use intact/ and blow/ each with first_448.bin plus time.h5 and coordinates.h5")
    args=parser.parse_args()
    check(args.directory,args.prefixes)
