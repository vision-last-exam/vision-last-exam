"""Render raw numeral witnesses. Run in the directory of Keystrokes.webm."""
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
# The source frame number is zero-based. Columns of the index contain
# the first actuator excursion, the column, then three (frame,x,y) views
# for before, depressed and released. No classifier is used.
INDEX = [
    (342, 4, [(337, 536, 134), (346, 535, 135), (355, 535, 134)]),
    (360, 4, [(355, 535, 134), (363, 533, 135), (371, 531, 131)]),
    (377, 6, [(372, 662, 136), (380, 659, 139), (388, 657, 133)]),
    (399, 6, [(394, 656, 132), (400, 660, 129), (407, 663, 126)]),
    (427, 7, [(422, 732, 131), (430, 733, 130), (438, 730, 126)]),
    (454, 4, [(449, 529, 120), (456, 528, 118), (464, 526, 115)]),
    (482, 6, [(477, 654, 125), (484, 653, 127), (491, 657, 120)]),
    (507, 3, [(502, 460, 110), (509, 458, 109), (516, 459, 101)]),
    (532, 7, [(527, 713, 118), (534, 710, 121), (542, 712, 119)]),
    (552, 8, [(547, 775, 122), (554, 762, 125), (561, 753, 119)]),
    (570, 5, [(565, 557, 115), (572, 556, 112), (579, 559, 112)]),
    (586, 3, [(581, 427, 110), (588, 429, 120), (595, 431, 142)]),
    (601, 2, [(596, 366, 144), (603, 374, 197), (611, 378, 226)]),
    (618, 3, [(613, 441, 230), (620, 442, 241), (627, 440, 241)]),
    (632, 5, [(627, 564, 243), (634, 566, 239), (642, 572, 228)]),
    (648, 7, [(643, 698, 229), (650, 704, 225), (657, 714, 218)]),
    (663, 4, [(658, 523, 214), (664, 523, 213), (671, 523, 209)]),
    (679, 3, [(674, 459, 206), (681, 453, 203), (688, 455, 197)]),
    (695, 2, [(690, 389, 194), (696, 382, 195), (703, 386, 196)]),
]

v = cv.VideoCapture("Keystrokes.webm", cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
need = {i for _, _, samples in INDEX for i, _, _ in samples}
photos = {}
for i in range(max(need)+1):
    ok, frame = v.read()
    assert ok
    if i in need:
        photos[i] = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
v.release()
strips = []
for first, col, samples in INDEX:
    strip = np.hstack([photos[i][y-42:y+42, x-26:x+26] for i, x, y in samples])
    # Display gain and magnification only in this diagnostic.
    strip = cv.resize(cv.convertScaleAbs(strip, alpha=2.4), None, fx=2.5, fy=2.5)
    panel = np.zeros((strip.shape[0]+28, strip.shape[1]), np.uint8)
    panel[28:] = strip
    cv.putText(panel, f"f{first}  C{col}", (6, 21), 0, .65, 255)
    strips.append(panel)
strips.append(np.zeros_like(strips[0]))
cv.imwrite("witness.png", np.vstack([np.hstack(strips[k:k+4]) for k in range(0, 20, 4)]))
