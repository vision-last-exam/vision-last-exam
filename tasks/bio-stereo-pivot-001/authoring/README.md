# Find a virtual pivot during a pigeon head turn

The challenge is to identify a single least-motion point in a moving head frame from two partial records. This is a geometric statistic of these recorded movements. It has no anatomical interpretation. It differs from flock neighbourhood and species recognition tasks.

SMART_BARN, Zenodo 7892951, CC BY 4.0. The first 120 synchronized stereo pairs in session 07 correspond to 100 Hz optical capture frames 1, 3, …, 239. All recorded poses are available for recomputing the reference, but most back samples and all but five head positions are withheld from solvers. The same visible rotation test is applied to reference and solution.

Recover the backpack translation using the marker pattern in both views. Estimate head translations independently by matching the silhouette to supporting planes of the rotated head rig. The bill and feathers make this orientation dependent. Estimate the bias at each position fix, then interpolate it by similarity of head rotation. Use the two-neighbour rule once to exclude isolated flips. Express motion in the moving backpack frame, eliminate the second point by centring and solve the remaining linear system. In the last ten frames, small correlated errors in the two estimates have a disproportionate effect.

## Source and reliability

Run `python3 authoring/recompute.py SESSION_DIRECTORY` and `python3 authoring/controls.py SESSION_DIRECTORY` from the task root with the extracted session named in NOTICE. The two crops start at (288,200) and (1280,256). Positions on the source landmark table for the even-numbered video frames were checked against the sparse paired samples. They return to fixed local coordinates at the stated sampling offset, with scatter over 2 mm for either one-row shift. This checks the archive's indexing.

The earlier prototype supplied head heights and averaged every frame without checking orientation continuity. That definition was retired. At indices 17 and 53 of the current clip, the rotations jump by 160.2° and 178.7° and immediately jump back by 162.1° and 175.6°. The stated rule flags these same frames at limits 45°, 60°, 90°, 120° and 150°. Keep the footage intact and apply the test once. Using all frames changes the optimum by 31.68 mm. The remaining 118 pairs give h = (−21.943, −39.197, 4.066) mm. The full world-space six-column fit has condition number 17.50 and residual RMS separation 7.86 mm. This residual is due to relative movement of the two rigs.

## Two measurements with different weaknesses

An intermediate version included horizontal head positions at every frame. Here every component of head position is withheld between successive fixes. Use frames 0, 25, 50, 75 and 100. There is no final fix. Holding the worked backpack solution fixed, solving on these five frames alone misses by 26.77 mm. Linear interpolation of the head centres gives 66.88 mm and a natural cubic spline gives 15.39 mm. Moving the head centre rigidly with the backpack gives 45.10 mm. A stationary backpack gives 158.50 mm.

The pixel scale is about 1.6 mm. The goal is to estimate the least-squares point over the whole clip, not an instantaneous location. We retained the previously specified 7 mm error allowance, about four projected pixels. A sensitivity check on the earlier height-only version gave a 95th percentile error of 6.17 mm under five-frame blocks of 3.2 mm head height noise and 3.2/√6 mm on each backpack coordinate. Full three-dimensional tracking can introduce larger correlated errors. This is not a statistical confidence bound. A uniform guess in a 40 mm cube containing the reference passes with probability at most 2.25 percent.

The worked reconstruction has 4.01 mm point error and median head origin error 2.36 mm. At a green-channel threshold of 120, three depths of silhouette strip and seven angular support limits all pass. Several yield identical supports. Five intensity thresholds and twelve sets of backpack tracking parameters pass separately. Angular kernel denominators 0.1, 0.25, 0.5 and 1 pass. Values 2 and 4 fail. The developer knew the reference.

## Why fit residual alone can mislead

Run `python3 authoring/check_poses.py SESSION_DIRECTORY`. In pose_a.csv the first nine columns are the estimated backpack rotation in row-major order, followed by backpack and head origins in millimetres. These are saved estimates from trial A. The predicted point misses by 9.511 mm even though the per-coordinate residual of 4.360 mm is smaller than 4.538 mm with the original measurements. Replacing only the estimated backpack positions with motion capture reduces the error to 3.024 mm. Replacing only the head positions gives 7.239 mm.

A's median backpack error across all frames is 1.43 mm, better than the worked estimate's 3.92 mm. But its last ten frames have median error 7.59 mm. Substituting just these ten frames of estimated poses into an otherwise measured trajectory moves the fitted point by 8.04 mm. Substituting the last ten poses of the worked reconstruction into A gives 2.81 mm error. Some errors cancel. For example replacing only the worked backpack positions with exact measured ones raises its error to 10.01 mm. A good score does not imply individually accurate trajectories.

## Short movements near the backpack

Run `python3 authoring/check_flow.py`. Trial B's saved estimates in pose_b.csv have the same columns as A's. Their fitted point error is 3.613 mm and their last ten backpack centres have median error 3.096 mm. For each of the four markers in each camera, project both reconstructions and start a Lucas-Kanade track at their mean start position. Compare each predicted displacement with the common image displacement. Retain tracks whose reverse pass returns within one pixel. In frames 110 through 119, at lag five and window 13 pixels, the left and right cameras retain 18 and 17 displacements. Median differences from the observed displacement are 3.15 and 1.04 pixels for A and 1.09 and 0.50 for B. All five windows from 9 to 25 pixels in steps of four favour B in both views at this lag.

Longer lags can leave no usable tracks. At the five-frame lag for frame 117, the only retained left-view point favours A. This is a post-hoc comparison on pixels used by the solvers, and the methods use related image features. The scoring reference comes from the separate pose data. The printed rows indicate camera, first end frame of the ten-frame block and lag, followed by groups of window size, valid count and median differences A/B. An empty group has no median.


## Frontier model self-evaluation

Separate Codex sessions received only the task instructions and assets. Each had a network-denied shell with Python, OpenCV, NumPy, SciPy and FFmpeg. Web search was disabled by instruction (web_search = 0). All attempts were graded after submission. Both models belong to the same family.

- GPT-6 Astra, run 1, reward 0. Used stereo feature tracking, pose anchors and joint least squares. Dropped frames 17 and 53. Reported coordinate RMS of 4.360 mm and uncertainty during late wing movement.
- GPT-6.2 Astra, run 1, reward 1. Reconstructed both rigs from stereo feature tracks and remaining logger readings. Excluded frames 17 and 53. Fitted both points together with RMS separation 7.31 mm.
- GPT-6 Astra, run 2, reward 1. Fitted the two points jointly using stereo features and retained anchors. Excluded 17 and 53 and retained 118 frame pairs. Alternative reconstructions differed from the submission by up to 2.94 mm.
- GPT-6.2 Astra, run 2, reward 1. Reconstructed head and backpack poses with stereo tracks, correcting at recorded poses. Used 118 frames after rejecting 17 and 53. Reported at most 1.74 mm coordinate spread over 12 calibration and smoothing variants.
