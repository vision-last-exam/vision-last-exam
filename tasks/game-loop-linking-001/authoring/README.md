# Reproducing link5_01

This task uses the original Vision Hard-Bench v4 PNG. The scene models five
closed nylon cords as chains of equal-radius capsules. Local lifts separate
strands at crossings. The renderer uses the same material for all five cords
and places the clasp labels away from crossings. This controlled simulation
provides an independent 3D record for a topology puzzle without requiring
a person to label the image by eye.

Run `python audit.py` in this directory with NumPy (tested with 2.3.5).
`geometry.py` reconstructs the source scene using seed 10101 and 180 vertices
per loop. The generator screens layouts for separated crossings in the table
plane, nontrivial linking and Gauss integral estimates within 0.04 of integers.
That numerical check is for generation only. Grading is exact.

The audit compares the integral estimates with the supplied ground truth
and reconstructs all 32 crossings using the perspective camera. It prints
the pair, pixel coordinates from the top left, upper strand and sign in
the order used by the reference solution. Reversing either loop flips
all signs for that pair and leaves the absolute linking number unchanged.

To render the original scene, run `python render.py` here with NumPy,
PyTorch, Pillow and DejaVu Sans Bold installed. A CUDA GPU is recommended.
The output is `loops.png`. Device, font and library differences may affect
pixels. Only the original PNG goes into the agent workspace.
