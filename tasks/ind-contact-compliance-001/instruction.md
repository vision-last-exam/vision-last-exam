# Infer hidden gripper contact compliance

`/workspace/input.mp4` contains 12 shuffled 32-frame attempts at 30 fps. A wrist collar and a cyan gauge dot are visible, while the jaws are hidden by a guard. The commanded wrist motion is common across attempts. At an unknown contact frame, the wrist shows one of three calibrated responses: `rigid`, `slip`, or `compliant`.

Use the first four blocks as calibration for the gauge dot and contact impulse scale. For each attempt return the mode, contact frame, and peak normal impulse in arbitrary calibrated units. Write exactly `{"attempts":{"01":{"mode":"rigid","contact_frame":<int>,"impulse":<number>,...}}}`. Contact must be within 2 frames and impulse within 20 units for every attempt. Mode labels must all match. Invalid JSON or extra keys score 0.
