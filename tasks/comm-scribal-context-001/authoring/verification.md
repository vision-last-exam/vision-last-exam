# Verification · v0.4.0

The same two crops and all 81 source entries remain. The prompt now supplies a base-letter offset for every sign, including the 44 floating M/V marks. It supplies neither the codes nor the context letters. This removes the previous ±1 attachment choice. The verifier requires all 81 entries in order, with no weighted error budget.

## Ground truth

[CREMMA Medii Aevi](https://github.com/HTR-United/CREMMA-Medieval-LAT/tree/292525969ad98380b398e6606a9c2a36d51913ae/data/Phi_10a135) graphematic records for [Philadelphia 10a 135](https://openn.library.upenn.edu/Data/0027/html/cpp_10a_135.html), scan 0010 lines 13–16 and scan 0012 lines 1–4. CC BY 4.0 annotations and Public Domain Mark images.

A second implementation checks the four source hashes, compares ALTO and plain text, and reconstructs all 81 offsets and five-character windows by retaining typed signs in a normalized string. The two exports belong to one source edition.

A1–A4 and B1–B4 correspond to prompt lines 1–8. The second index counts signs from 1. A single entry can have both an incorrect sign and incorrect context.

The checks establish fidelity to the source records. They do not constitute a second expert reading or an independent human solvability study. Model errors did not change this frozen version.

## Grading

Harbor 0.31.0 returned 1 for the reference solution and 0 for the empty agent. 15 verifier cases and 405 single-field mutations were checked. All mutations were rejected. Invalid inputs return zero without a failing process exit. See [case outcomes](cases.json). Offsets reveal positions but leave the sign types and surrounding letters to be read. Under independent uniform guesses of the eight sign codes alone, a perfect sequence has probability 8⁻⁸¹.

## Reproduction

From the task root run `python3 -B authoring/replay.py` to reproduce the three current rewards, including negative input controls. Run `python3 -B authoring/audit.py` with Pillow installed for the source check.

[Current xhigh evidence](astra-xhigh/README.md) · [Archived v0.3.0 High and xhigh evidence](previous-v0.3.0/README.md)
