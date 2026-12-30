"""Stress the decoded samples only. Keep all inverse gates and physics fixed."""
import sys
from pathlib import Path
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"solution"))
import recover


def perturb(data,shift):
    return np.clip(data.astype(np.int16)+shift,0,255).astype(np.uint8)


def test(folder):
    reference=recover.solve(folder)
    still=recover.Image.open
    open_movie=cv2.VideoCapture
    for delta in (-4,4):
        class Movie:
            def __init__(self,name):
                self.reader=open_movie(name)
            def read(self):
                ok,frame=self.reader.read()
                return ok,perturb(frame,delta)
            def release(self):
                self.reader.release()
        def photo(name):
            return perturb(np.asarray(still(name)),delta)
        recover.Image.open=photo
        cv2.VideoCapture=Movie
        try:
            assert recover.solve(folder)==reference
        finally:
            recover.Image.open=still
            cv2.VideoCapture=open_movie
        print('Decoded RGB offset',delta,'same unique inlet set')


if __name__=='__main__':
    test(Path(sys.argv[1]))
