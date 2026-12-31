# Replacing the pilot-selected windows in PR #423

The first submission (3953dbc) screened candidate pairs using the
error of a pilot acoustic estimate, including a 12 mL cutoff. This gave
the estimator a role in deciding what it would later be tested on.
That design was rejected under §2.1(5). The old scores and stability
claims do not apply to the replacement.

## Manifest before measurements

The schedule commit b34fd24 precedes the media and reference rebuild
31c3527. Run the following from this directory using the pinned
[localisation.csv](https://huggingface.co/datasets/bpiyush/sound-of-water/blob/f42b6f7dd87f3c12cee7806adc0216129194a63d/annotations/localisation.csv).
The first command needs only Python's standard library and the upstream
CSV. It does not open video files, listen to samples or load the manifest.

~~~sh
python -I schedule.py /path/to/localisation.csv | sha256sum
python provenance.py /path/to/localisation.csv
~~~

Expected schedule digest (UTF-8, LF, Python 3.11)
`6a68732e64bf27c52504f3d6de13e63be30d978b4f475e87f059ad84c1a4a45c`.

1. Take every upstream recording of container 41 marked clean, normal
   temperature, normal water and no background noise. This gives two
   recording sessions. The complete ws-kitchen session has exactly
   twelve pours, the number of sources in the original array. Use all
   twelve as questions. Use all seven vgg-mrcr pours for calibration.
   The sessions are disjoint. These recordings were available during
   the original work, so this is a retrospective redesign, not a new
   population or a prospective study.
2. In filename order assign the Cartesian product of four start fractions
   (30%, 34%, 38%, 42%) and three end fractions (70%, 66%, 62%).
   The central part of a recording limits foot and shoulder effects.
   The shortest gap occupies 20% of a recording. The builder verifies
   non-overlap against decoded timestamps including the propagation guard.
   One failed check aborts the build. There is no fallback window.
3. For the fixed 20-slot calibration budget, give each calibration pour
   two centres (42% and 66%). Assign the remaining six at 54% in filename
   order. Within each role order by SHA-256 of filename and first
   percentage. Round each fraction times the last zero-based index to
   the nearest integer with ties to even. The source digest and decoded
   frame count must agree with the manifest.
4. The assignments use neither prior optical traces, target spacing,
   acoustic quality, pilot residuals nor model predictions. Camera
   registration and the two coarse check rows are separate annotations.
   [provenance.py](provenance.py) recomputes membership, order and
   indices, including checks that reject eight modified manifests.
   [build.py](build.py) runs that check before slicing any media.

## Costs of removing selection

On the new files the unchanged old solver scored 11/12. It missed q10
by 18.837 mL at the unchanged 18 mL threshold, so its reward was zero.
[The complete diagnostic](legacy_estimator.json) retains this result.
Use the solution from 3953dbc on the revised assets to reproduce it.
No clip was swapped, shifted or removed after this result.

The increments are more clustered than before. One constant can hit
7/12. An independent uniform guess over [0, 1000] for each answer passes
with probability at most 4.74e-18. Even a solver handed the exact
unordered answers succeeds on 67,680 of 479,001,600 uniform permutations
(1.41e-4). These are different null models. See [chance.py](chance.py).
