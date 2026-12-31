# Inspect an encapsulated array of metal spheres

A simulated assembly has 24 × 24 × 24 possible sites. Each integer site (x,y,z), from 0 through 23 on each axis, contains one identical solid metal sphere or is empty. Identify **every empty site** from seven monochromatic parallel-beam radiographs in `/workspace/images/`. No prior on their number or arrangement is available.

All PNGs are linear 8-bit detector readings with the carrier material already compensated. Coordinates are zero-based pixel centres, column first, row second. Rays through k superposed sphere centres have intensity 240 exp(−0.06 k), with absolute error at most 1.3 gray levels including rounding. Each sphere has radius 4.25 in units where the lattice pitch is 16. Distinct projected spots do not overlap. For off-centre rays, attenuation scales with the chord length through each sphere.

- The named views xy.png, xz.png and yz.png project onto the indicated pair of axes (u,v) in that order. A site projects to (200 + 16u, 200 + 16v).
- The four remaining views a.png through d.png were exported without their orientation tags. They use the four sign pairs (s,t) in {−1,+1}² exactly once each, in unknown order. Their detector coordinates have been rectified to the z=0 plane. A site projects to (16 + 16u, 16 + 16v), where u = x + sz + (23 if s is negative, else 0) and v = y + tz + (23 if t is negative, else 0). No axes have been swapped or further reflected.

Write `/workspace/answer.json` as a JSON object with exactly one key `missing`, whose value is a list of distinct [x,y,z] arrays in any order. Coordinates must be JSON integers in [0,23]. No floats, booleans, nonfinite constants, duplicate keys or extra fields. Reward is 1 for exactly the set of empty sites (all absent spheres, no occupied sites), and 0 otherwise.
