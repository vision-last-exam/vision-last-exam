# art-musicbox-pins-001 authoring notes

- `generate.py` deterministically renders `environment/assets/musicbox_1.png` and
  `musicbox_2.png` (1600x1200 RGB, seed 2026122707): a polished brass cylinder
  (axis +x, R=0.045 m, |x|<=0.072 m) with 16 comb tooth positions spaced 0.008 m
  and 48 angular time slots; 28 bright cream-white pin studs (radius 1.2 mm)
  are painted at unique (tooth, slot) positions with |sin(alpha)| >= 0.45 so
  each is visible in one of two opposite pinhole views (C1=(0,0,0.30),
  C2=(0,0,-0.30), f=1800 px, principal (800,600)).
- GT: earliest six pins by time slot are (tooth 5, slot 4), (2, 5), (16, 6),
  (2, 7), (1, 8), (11, 11) -> hex code `41F10A` (tooth t maps to
  `0123456789ABCDEF`[t-1]).
- `solvability_check.py` reads only the two public PNGs: thresholds the bright
  pins, finds connected components, back-projects each centroid through the
  stated pinhole ray and nearest ray-cylinder intersection, quantizes to
  (slot, tooth), merges the two views, sorts by time slot and decodes the
  earliest six -> recovers all 28 pins and `41F10A` exactly.
- `reference_meta.txt` stores the generated pin list for author reference.
- Frontier-model evaluation logs: to be provided by the maintainers/evaluator
  in the PR thread per project workflow.