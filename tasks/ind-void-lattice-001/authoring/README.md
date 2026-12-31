# Reproduction and uniqueness

Run `python3 authoring/generate.py` with NumPy and Pillow. A single seeded draw sets the occupancy before rendering. No site was discarded or changed after reconstruction. The model assumes parallel monochromatic beams, flat-field correction, negligible scatter and point sampling. The rectified diagonal detector uses squared transverse distance dx² + dy² − (s dx + t dy)²/3, the squared norm after projecting out the ray direction. At a spot centre every occupied site contributes one full diameter of attenuation. Adjacent distinct centres are at least 16 sqrt(2/3) apart in the physical detector plane, greater than the sphere diameter 8.5.

The intensity gap is smallest at 23 versus 24 occupied spheres, where it exceeds 3.5 levels. Two error intervals together span only 2.6. The PNG-only oracle checks the recovered integer counts, builds ideal full-array ray capacities, then subtracts observed counts. Each residual is the number of vacant sites still needed along the ray.

The oracle tests all 24 assignments of oblique views. A zero residual forces all remaining sites present. A residual equal to the number of unknowns forces them absent. Every deduction is necessary. Negative residuals or insufficient available sites reject 23 assignments. The last resolves all 13824 sites with zero unknowns and satisfies all rays. Thus there is no second occupancy or orientation solution. The independent trial identified the orientations via marginal counts instead.

## Blind trial

Codex (GPT-6), fresh context, web_search = 0. Only the prompt, PNGs and local tools were used. Network access was prohibited by instruction, without OS-level isolation. The returned JSON scored 1. Run `blind_solve.py` in a scratch copy of the assets directory to reproduce. The solver had no generator or reference. Both prompt-only and auxiliary-metadata-only controls use the empty array for the requested field and score 0. There are no auxiliary files. These controls check the schema and absence of defaults, not all conceivable guessing strategies.

### Solver's method

I converted each centre intensity I to an occupied-site count by rounding −log(I/240)/0.06. All reconstructed intensities were within the 1.3-level tolerance. Comparing the two marginal sums of each diagonal view with the corresponding projected xz and yz counts uniquely identified the signs as a (−,−), b (+,+), c (−,+) and d (+,−).

For every ray, I subtracted the known occupied sites from its required count. When the remainder was zero, I marked every unresolved site on that ray empty. When the remainder equalled the number of unresolved sites, I marked them all occupied. Repeating these forced deductions resolved all 13,824 sites, including 1,528 empty sites. Reprojecting the result reproduced every count in all seven views.
