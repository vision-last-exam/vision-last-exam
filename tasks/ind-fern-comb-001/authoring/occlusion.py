"""Verify that changing everything loaded behind the lid does not alter an RGB frame."""
import sys,json
from pathlib import Path
import numpy as np
from motion import Shoot,Studio
shoot=Shoot(Studio(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()))
# First 52 frames contain the camera sweep. Thereafter the view is stationary
# with one complete crank cycle every 20 frames and holds at its dead center.
frames=list(range(170,222))+list(range(225,245))
for f in frames:
    shoot.empty=False
    x=np.asarray(shoot.frame(f))
    shoot.empty=True
    y=np.asarray(shoot.frame(f))
    assert np.array_equal(x,y),f
print('matched loaded and blank controls for',len(frames),'poses')
