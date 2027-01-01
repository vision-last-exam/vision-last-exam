# A straight probe in a CT-labelled air pocket

The answer is one line through one connected region. A long cavity can curve around the seed, so its length or principal axis alone does not determine whether a straight shaft fits.

## What the label measures

[Andriiashen’s FOD data](https://doi.org/10.5281/zenodo.6901633) give the projection images and a full-scan segmentation. This is the first test fruit by ID on its last recorded day, `s01_d10`. Of the original 1,440 views, 360 are archived. The task uses every fifteenth archived view, starting at zero. [source.json](source.json) lists the 24 files.

The reference is the published internal-air class (4). The two thin partitions below have measurable attenuation. The class map joins the air on either side. The prompt explicitly keeps both partitions in the labelled pocket. The nominal line therefore describes a virtual fit in that map.

![Reconstruction from all archived angles and the corresponding label section](septa.png)

[septa.py](septa.py) backprojects all 360 archived views into the plane of the reference segment and the transverse direction closest to the scanner axis. Its centre-line profile has peaks at zero-based sample indices 19 and 125. Nearest-neighbour lookup in the segmentation gives class 4 at every position along that line. The verifier interpolates distances, as specified below. Only this diagnostic uses the additional views.

## Measurement and uniqueness

Reversing the slice order aligns the labels with detector rows. The class contains 648,807 voxels, matching the source volume table. Each step is 0.228093852 mm after fourfold binning. [replay.py](replay.py) checks the 24 images, the label counts and every squared distance stored in [clearance.npz](../tests/clearance.npz).

At integer grid centres, clearance is distance to the nearest centre outside class 4. Between centres the grader interpolates the distances after taking square roots. At a nominal radius of 1 mm, 45,149 grid points are eligible as endpoints. The full scan has one maximizing pair up to reversal, **(272, 235, 357) and (240, 290, 309)**. Its squared length is 6,353 grid units squared. The length is **18.18038 mm**, with minimum clearance **1.02322 mm** across 513 positions.

[certify.py](certify.py) keeps every possible tie. If an interpolated sample reaches radius R, at least one cell corner reaches R. Distance to a fixed set is 1-Lipschitz, so all corners of that cell reach at least R − √3 in grid units. Consecutive samples move less than one voxel per axis even for the longest possible diagonal. The endpoints must therefore belong to the same 26-connected component at that lower threshold. A preliminary search supplies a lower bound. The final pass checks every pair that can equal or exceed it.

## Boundary scatter and grading

The radial allowance comes from three separate **Training** scans. We kept the original attenuation calibration scan and added the first two other specimen IDs with day-9 training data, excluding the test ID. The same cone geometry, angular stride, physical smoothing and 0.0050 cutoff are used throughout. On s08_d06, soft material has a median attenuation of 0.005673 per voxel and neighbouring air and tissue labels have median midpoint intensity 0.004996.

[calibrate.py](calibrate.py) compares the full-scan clearance with the 24-view estimate at centres in the first voxel-wide band inside the 1 mm limit. The estimate subtracts half a pitch from the reconstructed distance to the nearest non-air centre, clipped at zero. We compute the 90th percentile of the absolute error within each scan.

| Training scan | Centres in the band | Absolute error, 90th percentile |
| --- | ---: | ---: |
| s02_d09 | 28,760 | 0.599 mm |
| s04_d09 | 196,237 | 0.861 mm |
| s08_d06 | 1,405 | 0.371 mm |

Taking the median of the three percentiles gives each fruit equal weight. The result, 0.59853 mm, rounds outward to **0.60 mm**. This is a typical per-fruit scale. The table shows the variation across fruit. The score requires at least **0.40 mm** clearance at every sample. For length we budget one boundary displacement at each end and round the sum outward to a whole number of grid steps. That gives **6 steps (1.36856 mm)**. The original eight reconstructions span **1.34538 mm** in length. [calibration.json](calibration.json) records the measurements independently of the test line. Neither allowance enters the optimization of the reference label.

## Reconstructing the line

[solver.py](../solution/solver.py) reads only the 24 workspace images. A smoothed ramp filter and cone-beam backprojection put all voxel centres on the native lattice. The rind separates internal low-attenuation regions from the exterior. The solver checks candidate segments at all 513 positions. Among feasible spans within one boundary allowance of the longest recovered span, it prefers the highest mean clearance. This favours sustained interior support over a marginal gain at a noisy endpoint.

[phase_check.py](phase_check.py) repeats the eight sampling starts at 0.0050 in (z up, y, x) order. The original two-step reconstruction passes only 3/8. Seven lines meet the old length tolerance, but five lines fail the old clearance test and two touch a non-air label. Changing the tolerances alone recovers one additional pass.

| Reconstruction and selection | Original score | Revised score |
| --- | ---: | ---: |
| Original two-step lattice and original search | 3/8 | 4/8 |
| A single two-step lattice interpolated to full size before fitting | 0/8 | 6/8 |
| Native backprojection, restricting both endpoints to each parity in turn | 8/8 | 8/8 |
| Native backprojection, unrestricted endpoints (submitted solver) | 1/1 | 1/1 |

In the interpolation control, two lines still touch non-air labels. The submitted solver computes every native value directly from the radiographs. It has no stride-two starting phase. In the endpoint test we keep that full field fixed and allow endpoints on just one of the eight sublattices at a time. The lengths range from 17.885 to 18.259 mm and minimum clearances from 0.757 to 0.940 mm. These are numerical sensitivity checks on one fruit.

The unrestricted solver returns a line of 18.404 mm with 0.757 mm minimum clearance. At the same resolution, taking the longest apparent line without the support comparison gives zero clearance at one endpoint. [phases.json](phases.json) contains the lines, individual scores and spreads. In a separate [control](diagnostic.json), taking the principal axis of the largest eroded component fails all ten combinations of projection model and threshold.

![Clearance profiles from the full-scan label volume](evidence.png)

## Blind evaluation

We locked the new prompt and verifier before a fresh GPT-6.3 Astra High run. Codex CLI ran with local code execution, web search disabled and outbound tool access blocked in Windows MXC. Before reading any input, a TCP probe returned WSAEACCES (10013). The [run records](runs.json) include the sandbox flags, input hashes, tool counts and token usage.

| Input and method | Length | Minimum clearance | Samples below 0.40 mm | Current reward |
| --- | ---: | ---: | ---: | ---: |
| [Revised prompt and images](visual.json) | 18.476 mm | 0.822 mm | 0 | 1 |
| [Prompt only](prompt.json) | 24.406 mm | 0.000 mm | 469 | 0 |
| [Geometry only](metadata.json) | 18.248 mm | 0.000 mm | 513 | 0 |
| [Prior visual answer replayed](previous_visual.json) | 18.801 mm | 0.000 mm | 24 | 0 |

The new High run took 559 s. It reconstructed the volume, searched straight segments and compared candidate clearances across six reconstructions. Its answer passes both grading rules. The earlier run at `beed47a` used the original prompt, with offline instructions only. Its answer met the length bound but failed at the first endpoint, with 30 samples below the previous limit. The two runs used the same radiographs.

## Reproduction

Run from the task directory with Python, NumPy, SciPy and OpenCV. The first command verifies input hashes and regrades all saved lines.

    python authoring/regrade.py
    python authoring/certify.py
    python authoring/phase_check.py
    python authoring/controls.py
    python authoring/evidence.py

For the source checks, pass the directory containing the extracted `Avocado/` folder.

    python authoring/replay.py /path/to/archive
    python authoring/calibrate.py /path/to/archive
    python authoring/septa.py /path/to/archive
