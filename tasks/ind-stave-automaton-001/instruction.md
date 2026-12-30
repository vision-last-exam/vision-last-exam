# The draughtsman's barrel

The staves of a mechanical drawing machine have been taken off their drum and mixed up. There is no intact view. Reconstruct the **pen's excursion during one pass** using the silent inspection film and two different wood records in `/workspace`. This is a controlled physical simulation. All measurements below are in mm.

## What survives

One figured board was crosscut into **192** staves. They used to pass the followers in their original order along the grain, all mounted the same way round. At each of the **191** interior joints the maker saved a thin central witness slip. These are now loose, in a different random order from the staves. All the wood is present. The exposed finishes in the movie are protective shoes, fitted after inspection.

Use local coordinates on the original board. Each stave spans 0–11 along the grain (x), 0–18 across its thickness (y) and 0–54 down its height (z). Stave pitch in the stock is 12. A witness records the transverse section halfway across the 1 mm stock allowance between neighboring staves. Only y from 5 to 13 survives on that slip.

* `slips-01.jpg` through `slips-12.jpg` show stained witnesses with dark latewood. Each plate holds sixteen 200-pixel bays from left to right, with the last bay on the last plate empty. The exposed area starts 12 px into each bay and spans 176 px. A witness may have been turned over, so y can increase or decrease to the right. The top is always z = 0.
* `relief-01.jpg` through `relief-24.jpg` show paired negatives of brushed corner bevels. Each plate holds eight 240-pixel bays corresponding to the eight staves in that rack in the film, in the same left-to-right order. Within each bay the two fields start 20 and 127 px from the left and span 93 px each. The gray relief extends from its straight left edge to a waving lip against black. Dense latewood stands proud after brushing, leaving a trough in the negative. It is lit from above, so expect dark and bright flanks.
* Both microscopes are orthographic, 22 px/mm in the displayed coordinates. The first wood row is row 30 counting from zero. The next 1188 rows including this one span z = 0 to 54, top to bottom. Measure distances from pixel edges.

On each negative let u increase to the right in mm from its straight edge. The cut depth h varies along z and is the visible width at that level in mm. The **left negative** is the departing corner, with y = u and x = 11 − h + u. The **right negative** is the arriving corner, with y = 18 − u and x = h − u. Thus each witness belongs between the left negative of one stave and the right negative of its successor. The two negatives are different cuts of the same stave. They do not touch each other.

There are ten continuous latewood bands through this stock. Their widths and trajectories vary. In transverse section each center is locally a shallow parabola in y. Its quadratic coefficient is near −1/(2R), where R is approximately 35 plus the band's central z. Local departures of about 0.0035 per mm are normal. At true joints the ten-band RMS discrepancy between continued transverse centers and measured lip centers is at most 0.15 mm per corner under the inspection calibration. The corresponding RMS difference in Gaussian band breadth (standard deviation in z) is at most 0.075 mm. These are material inspection bounds, not tolerances on the requested answer.

## Reading the machine

`rack.mp4` shows 24 racks in succession at 10 fps. Each rack lasts exactly 15 frames with a straight-on view in the middle. The upper and lower brass studs actuate the **turn** and **feed** followers respectively. In the straight-on view each stud sits at either the left or the right end of its own dark slot. Their effective phases are 2.5 and 8.5 respectively, measured from the start of that stave's 12 mm pitch on the drum.

Both followers begin clear. In order of increasing travel, each stud holds its own follower high over a span of 8 centered on its phase. Only a fresh lift fires the pawl. Overlapping spans on the same track give one uninterrupted lift. At simultaneous lifts turn acts first. Start before either stud on the first stave and stop after both on the last, without wrapping.

The pen starts at (0, 0) facing north, with east positive X and north positive Y. Turn rotates its heading clockwise by one quarter turn in place. Feed moves it one unit straight ahead.

## Answer

Write exactly one UTF-8 JSON object to `/workspace/answer.json` with these three keys.

* `final` is the pair [X, Y] at the end, as a JSON array.
* `peak2` is the greatest squared distance X² + Y² reached from the origin.
* `first` is the first stave ordinal in **restored pass order**, numbered 1 to 192, on which the peak is attained. Include the initial rest as ordinal 0.

All numbers must be exact JSON integers. No decimals, booleans, duplicate or extra keys, or trailing content. All three results must match for credit.
