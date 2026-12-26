# Digitize the scope sweeps

Read the ten simulated oscilloscope views /workspace/assets/sweep00.png through sweep09.png in filename order. Each shows a separate green trace on a planar screen under a different perspective projection. The four orange dot centers mark the corners of the ten-by-eight division graticule. The central intersection is zero, time increases rightward at 1 ms per division and voltage increases upward at 1 V per division.

For each sweep recover instantaneous voltage at the 19 times from -4.5 through +4.5 ms inclusive in steps of 0.5 ms. Follow the centerline through grid crossings. Return an array of ten arrays of 19 voltages in volts, in increasing time order. Each value must lie within 0.13 V of the underlying continuous signal, including the endpoints of that tolerance.

Write only the requested JSON array to /workspace/answer.json in UTF-8, at most 65536 bytes. All dimensions and ordering are mandatory. Values must be finite JSON numbers, never strings or booleans. Missing, malformed or extra data fail. The reward is 1 only if every entry passes, otherwise 0.
