# Loom observations

Run `python solve.py` from /workspace with NumPy and OpenCV to recreate the measurements, contact sheet and full sequence. With no prior answer file, `python solve.py --submit` additionally creates the JSON. It refuses to overwrite an existing answer.

This is a human-annotated reconstruction. The selected endpoints indicate the approximate horizontal extent of the working pass. Frame indices are zero based. In measurements.csv the sample uses x1 inclusive, x2 exclusive and y ± 6 pixels in the MP4. The yellow markers on measurements.jpg sit just above the sample center. A Fourier peak across the warp provides the local pitch. Ratios are approximate spans in thread spacings, subject to perspective and hand marking. Small differences need corroboration. Relative height is a separate coarse check, using the teal height near the left edge divided by a scale estimated from three horizontal ties below. Hands, beating and blur affect these measurements.

## Visible checks at close joins

* At T the right edge of the working course is farthest out. P initially shows the free length to the left. P11–P20 rearrange the same length and leave a small raised end on the right, visible again in R0.
* N carries the length right. L returns it left and parks the tool above the white band on the right. Its bottom edge has a gap to the band in L8 and S0.
* K2–K3 displace the old loop toward and below the orange tuft. K ends with the free length on the left and the scraper lifting. M starts in that pose. At the end of M the scraper rests at the band. Q lifts and lowers the strand at the left edge. The tool position and the small raised left edge persist into C0. V5–V6 park the tool again, farther left over the white rectangle, as in X0.
* The hanging loop is low and right in A1 and W4. It crosses higher relative to the ties in E and F. A small curl tightens near the fringe in D and B. The parked white bobbin left of the fringe changes from upright in D4 to tilted by B3.
* U1 pulls the fringe left. U4 and J0 show the scraper held at the right and the free length to the left. J parks the scraper and G uses it on the next pass. The white bobbin remains tilted. H1 sweeps the orange tuft far left.

The alternating order applies to the visible broad sweeps identified here. It does not require every cut to contain an entire pass. M, Q and J are treated separately. The program checks the loop groups and the known X position before writing.
