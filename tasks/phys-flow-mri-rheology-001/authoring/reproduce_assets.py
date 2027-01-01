#!/usr/bin/env python3
"""Generate only the three image inputs from checksum-verified original data."""
import argparse, hashlib, io, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
SRC_MD5='cc81a4f33eb01b1c57b125ab39fe24d0'

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 assert hashlib.file_digest(a.source.open('rb'),'md5').hexdigest()==SRC_MD5
 a.output.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(a.source) as z:
  for src,dst in [('u_x.npy','radial.png'),('u_z.npy','axial.png'),('mask.npy','lumen.png')]:
   raw=np.load(io.BytesIO(z.read(src)),allow_pickle=False)
   # The source's stated crop, centered on the measured symmetry mid-plane.
   v=raw[:139,70,115:400]
   if src=='mask.npy':
    image=np.where(v>.5,255,0).astype(np.uint8)
   else:
    # Archive velocity physical scale validated independently by published inlet mean and peak.
    assert np.max(np.abs(v))<=.25
    image=np.rint((v+.25)*65535/.5).astype(np.uint16)
   Image.fromarray(image).save(a.output/dst,format='PNG',compress_level=9)
   print(dst, image.shape,hashlib.sha256((a.output/dst).read_bytes()).hexdigest())
if __name__=='__main__':main()
