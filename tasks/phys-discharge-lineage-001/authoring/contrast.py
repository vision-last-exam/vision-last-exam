from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
import sys

d = Path(sys.argv[1])
for k in range(1, 7):
    v = np.stack(
        [
            np.asarray(Image.open(i).convert("L"), np.float32)
            for i in sorted(d.glob(f"V{k}_*.webp"))
        ][:-1]
    )
    c = gaussian_filter(v, (0, 0.65, 0.65)) - gaussian_filter(v, (0, 7.0, 7.0))
    print("V", k)
    for i, (u, l, x, w) in enumerate(
        [(45, 135, 54, 171), (150, 220, 53, 115), (295, 491, 150, 380)]
    ):
        a = np.percentile(c[:, u:l, x:w], 99.75, axis=(1, 2))
        print("region", i, " ".join(map(str, np.rint(a).astype(int))))
