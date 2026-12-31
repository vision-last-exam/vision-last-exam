# A bound over the line permutation and all circular starting angles

Use a separate output directory. The scripts read the 33 PNGs, import
the reference solver and use NumPy, Pillow and SciPy. If the solver has
already printed its JSON diagnostic, add `--fit solver.json` to the first
command. To import a solver from another location, add
`--solver /path/to/solve.py` to both commands.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B authoring/certify.py "$ASSETS" proof
python -B authoring/check.py "$ASSETS" proof
```

The checker needs only the PNGs, the solver's feature and score functions,
`fit.json` and `phase-dual.npz`. It remeasures closure periods and the
timing offset. Run with assertions enabled. The reported bounds apply to
the fitted geometry and the measured score tensors. They cover every one
of the 22! permutations together with every one of the 180^11 starting
angle sequences on the two-degree grid. They do not compare different
geometries, changes to the score model or angles between grid points.

## Reasoning

At ring r and phase t, let K[r,t,a,i] be the measured contribution of
assigning file a to grid coordinate i. Each ring contributes the mean over
22 assignments. The remaining terms couple consecutive phases. A feasible
solution uses a single permutation for the entire survey.

The generator finds correction matrices C[r,a,i] whose sum over r is zero
for every pair a,i. Adding these to K leaves every feasible score
unchanged. Allowing a different permutation at every ring can then only
increase the maximum. The checker solves 11 times 180 assignment problems
and verifies their row and column price inequalities. A chain dynamic
program computes a suffix upper bound for each starting phase. This relaxes
agreement of assignments without removing any phase or phase transition.

Whenever a prefix and its best possible suffix fall below the feasible
lower bound, the checker discards every completion of that prefix. It
counts discarded and retained paths. On every retained path it restores
the single permutation and solves the pooled assignment. On the witness
path it also excludes each selected pair in turn. Every different
permutation must omit at least one such pair. Strict separation from all
these competitors proves uniqueness.

The first pass considers every answer. The second rules out the winning
file at 285 cm from the outset and optimizes over all remaining answers.
The generator uses floating-point updates to find the corrections.
Checking uses signed integer arithmetic. Each measured score is scaled
by 2^33 and rounded downward for feasible lower bounds or upward for
upper bounds. The correction matrices are centered exactly as integers.
The solver's own float32 reductions may differ in the last decimal places.
