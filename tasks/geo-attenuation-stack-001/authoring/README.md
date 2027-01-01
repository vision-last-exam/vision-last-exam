# Six-view construction: reviewer notes

This is an exact, discrete fabrication problem, not a
claim that tomography uniquely reconstructs a forest. The six PNGs are
the full specification. Each block is a repeated, noiseless integer
measurement; there are no hidden constraints on texture, geometry or
the original point cloud. A different cube that gives the same images
also passes. The payload of tests/gt.json can be recovered in full
from the public PNGs by reading every eighth pixel and dividing by 3.

## Independent existence certificate

The input measurements were computed from [FOR-instance v1](https://zenodo.org/records/8287792)
(TUWIEN/test.las from FORinstance_dataset.zip, CC BY 4.0, see NOTICE).
Use Python 3 with laspy 2.6.1, NumPy and Pillow to rebuild the derived
files in a separate directory:

```sh
python authoring/build.py "$SOURCE/TUWIEN/test.las" "$NEW_DIR"
python -m unittest discover -s authoring
python authoring/audit.py
python authoring/residuals.py "$OUTPUT_DIR"
```

The builder checks the uncompressed LAS checksum and takes returns with
positive treeID. In the plot-local frame it bins them at 0.24 m and crops
a fixed 64-cube starting at (12,80,48). The 414,722 returns occupy
72,818 distinct voxels. Each ray counts a voxel at most once even when
it has multiple returns. The reference algorithm thresholds the archived
local hit multiplicities to build one binary stack. It does not use an
LLM label, the submitted answers, or the grader. It is a witness from
the original data, not a blind reconstruction algorithm.

The image builder scatters points into bins, the evaluator accumulates
slices, and audit.py uses flat addresses and bincount against the PNGs.
The witness satisfies all 36,672 counts by all three methods. The unit
tests cover transposition, boundary bins, bad JSON, and a single voxel
flip changing six readings. A control that knows the support and total
and fills the 72,818 brightest feasible locations fails 27,129 bins.
Even after excluding all empty rays, 179,081 sites remain candidates.

## Blind results

Four independent, fresh Codex CLI sessions used GPT-6.3 Astra xhigh,
3600 seconds per session, Python/vision tools, no web calls and no GPU.
A local controller handled model requests. Each offline answer container
had one read-only asset mount. It exited before a separate grader ran.
All four counted submissions were valid. See blind/runs.json for the
frozen input manifest, timings and anonymous receipts.

| Counted run | Occupied | Incorrect bins A/B/C/D/E/F | Total | Reward |
| --- | ---: | --- | ---: | ---: |
| 1 | 72,816 | 2 / 2 / 2 / 2 / 2 / 2 | 12 | 0 |
| 2 | 72,818 | 2 / 2 / 2 / 4 / 4 / 4 | 18 | 0 |
| 3 | 72,818 | 306 / 348 / 314 / 354 / 376 / 372 | 2,070 | 0 |
| 4 | 72,818 | 234 / 240 / 204 / 276 / 258 / 290 | 1,502 | 0 |

In the initial batch, attempts 1, 3 and 4 count. Attempt 2
also produced a nonpassing file (1,476 discrepancies), but its exam
container reported OOMKilled=true. It was excluded and replaced, not
used as a model failure. In the replacement run one optional search
kernel failed; the solver continued, improved an existing candidate
and submitted a complete, independently checked result. No exam in
the table timed out or had an OOM flag. Row 4 is a separate retest on
the same inputs; an interrupted attempt without a submission was excluded.

The bottleneck is coupled binary placement. A single edit affects all
six views. In order, the best possible single flip changes aggregate
absolute error by +4, +2, 0 and 0; none can improve it. Runs 2 through
4 even get the exact total mass. The first run cannot simply
add the two missing sites. These observations do not establish global
optimality or the impossibility of finding a better stack.

**Sensitivity:** every nonzero residual in the four runs has magnitude
one. All four would pass a different task allowing a one-count error
per bin. Exactness was fixed before testing and is meaningful only for
this digital construction, not for noisy field sensing. Two runs match
over 99.95% of bins. No human-only success rate is claimed.

To replay a specific answer into a new output directory, run:

```sh
python tests/evaluate.py authoring/blind/answer-1.json "$OUT/report.json" "$OUT/reward.txt"
```

Compare the parsed report with authoring/blind/grading-1.json and repeat for 2 through 4.
residuals.py can render all six panels with cyan deficits and orange
surpluses for each submission. No raw conversations are included.
