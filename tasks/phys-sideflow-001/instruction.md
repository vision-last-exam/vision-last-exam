# How much fluid went through the bend?

A pump sends liquid through a rigid, curved replica of a vessel. The scans here cover a single unbranched part of the inlet. The available velocity channel looks sideways. Recover the volume flow rate along the tube over one pump cycle, in mL/s, from these measurements. Report flow towards decreasing section number as positive. Treat the liquid as incompressible, the walls as stationary and impermeable, and the flow as periodic.

## Measurements

- In /workspace, anatomy.png is one magnitude image of the tube. The 20 phase-contrast MR images side00.png through side19.png sample successive times 40 ms apart, starting at the scanner's first trigger phase.
- Each 16-bit grayscale PNG is a grid of 8 rows by 10 columns with no gaps. Each tile is 42 rows by 64 columns and shows one cross-section. Sections 0 through 79 run in row-major order. The same pixel addresses correspond across all images.
- Increasing column within a tile is +x, increasing pixel row within that tile is +z, and increasing section number is +y. The grid spacings in x, y and z are 0.34375, 0.34375 and 0.375 mm. The acquired spatial resolution is about 0.75 mm.
- A stored sample p in a side image encodes the **x component** of velocity in cm/s as 10*p/4095 - 5. This phase measurement wraps every 10 cm/s. Use the native stored values. Magnitude is in arbitrary units. The other two velocity components are withheld.

## Answer and scoring

Write /workspace/answer.json as a JSON object with exactly one key, "flow_ml_s". Its value must be a list of 20 finite JSON numbers with absolute values at most 1000000 in time order, one for each phase. Use absolute rates, without rescaling the curve.

The reference is an axial measurement in a separate scan of the same pump setting, calibrated to the recorded mean delivery. The two scans have independent trigger origins. The verifier considers all 20 circular shifts of the reference. It does not reverse time or fit a gain or offset.

For full credit, the smallest sum of squared errors over these shifts must be at most one quarter of the sum of squared deviations of the reference from its own mean. Otherwise the reward is zero.
