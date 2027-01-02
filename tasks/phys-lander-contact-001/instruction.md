A small unpowered lander tumbles toward a boulder field in very weak gravity. A second spacecraft took these pictures while pulling away. When did the lander hit the ground?

The 17 photographs in /workspace/view00.png through /workspace/view16.png are consecutive, 32 seconds apart. Take the first exposure as time zero. Each shows the same fixed sensor window with square pixels and one common linear grayscale stretch, clipped at white. The lander stays in the window. It spans a few pixels and can look either bright or dark as it turns.

Two distinct contacts occur during the sequence, separated by a ballistic flight. Report the onset of each contact. A short cluster of taps against the same obstacle counts as one contact.

Write /workspace/answer.json as a JSON object with exactly one key, "seconds". Its value must be a list of two strictly increasing finite numbers between 0 and 512 inclusive, in seconds after the first exposure. Each time must be within 8 seconds of its corresponding onset, inclusive.
