import laspy
import numpy as np


# Pixel width is 4 millimetres. Each occupied cell holds one measured return.
def scan(src, step=4):
    imgs = np.zeros((2, 4000 // step, 14000 // step), np.uint16)
    for img in imgs:
        img[:] = 0
    with laspy.open(src) as a:
        for pts in a.chunk_iterator(500000):
            x = np.floor((np.asarray(pts.x) * 1000 + 15800) / step).astype(int)
            y = np.floor((2000 - np.asarray(pts.z) * 1000) / step).astype(int)
            w = np.rint(np.asarray(pts.y) * 1000).astype(int)
            keep = (
                (x >= 0)
                & (x < imgs.shape[2])
                & (y >= 0)
                & (y < imgs.shape[1])
                & (w > 0)
                & (w < 11000)
            )
            j = (w >= 5500).astype(int)
            dist = np.where(j == 0, 5500 - w, w - 5500)
            np.maximum.at(
                imgs, (j[keep], y[keep], x[keep]), dist[keep].astype("uint16")
            )
    for j in range(2):
        good = imgs[j] > 0
        imgs[j, good] = 5500 + imgs[j, good].astype(int) * (1 if j else -1)
    return imgs
