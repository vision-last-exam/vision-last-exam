# Checking the v4 cup shuffles

These original Vision Hard-Bench v4 renders are controlled tracking trials.
The gold ball identifies a cup during the reveal. It is omitted during
the shuffle. The target is the cup identity, with no free ball physics.
The planner moves each pair along smooth paths between fixed slots,
using depth offsets and vertical arcs to separate them. It checks
framewise clearance against the other cups before accepting a swap.
The camera moves continuously. The stationary screen edges and the
cup silhouettes above them provide references while the numbers are absent.

Run `python audit.py` here with NumPy. It uses the original planner
with an added event log and compares the replayed slot assignments with
the initial and final x-coordinates of both cups for every exchange.
It also checks the settled positions of all ten cups and the labels in
`../tests/gt.json`. Frame numbers are zero-based and slots are one-based.

| Clip | Seed | Screens | Total swaps | Target swaps | Last target swap |
| --- | ---: | ---: | ---: | ---: | --- |
| v4_vid_01 | 12101 | 1 | 85 | 19 | 379–393 |
| v4_vid_02 | 12202 | 2 | 77 | 18 | 379–397 |

For the first clip inspect the right edge of the screen. In the second
clip follow the rising rim behind the left screen in the final exchange.
Compare the motion with the row of numbered slots at frames 402–431.
The audit logs the frame range and slot change for every target exchange.
Only the two original MP4 files are copied to the solver workspace.

To reproduce the scenes, run `python render.py` here with NumPy, Pillow,
PyTorch, FFmpeg with libx264, and DejaVu Sans Bold installed. A CUDA GPU
is recommended. The script writes two MP4s in the current directory.
Font, device, and encoder differences can affect the output bytes.
