# How much work did it take to pull this bond apart?

A testing machine pulls two identical composite strips apart very slowly. The crack in the adhesive can advance between exposures. The side camera shows a short section of both arms. The advancing crack front is to the left of the window and both loading pins are to its right.

Estimate the machine work over the photographed opening stroke and the tensile force at its last exposure.

## Measurements

All photographs in `/workspace` use one fixed camera with nearly orthographic projection and square pixels. Each arm has uniform cross section and bends elastically. Each pin can rotate freely. The two equal and opposite vertical forces act at a common nominal column x = 480, measured from the leftmost column x = 0. The local image scale is approximately 13.25 pixels per mm.

- `closed.png` shows the closed geometry.
- `cal.png` is a calibration exposure from an earlier loading of the same specimen. The load cell read 134.452 N and the increase in pin separation was 6.133692 mm. The free length of each arm may have changed since then.
- `view01.png` through `view23.png` are the consecutive available photographs of one subsequent opening stroke, in time order.

Let d be the increase in vertical separation of the two pins in mm and F the magnitude of the force on one pin in newtons. For each successive pair of the 23 views, multiply the change in d by the mean of the two endpoint forces. Sum those 22 increments. The reference uses synchronized machine readings at those same exposures.

## Answer

Write one JSON object to `/workspace/answer.json` with exactly two keys, `work_mJ` for that sum in millijoules and `end_N` for F in view23 in newtons. Both must be positive finite JSON numbers. Score 1 requires both absolute relative errors to be at most 10%, inclusive. All other answers score 0.
