# The river tower

Restore the cylindrical lining of a porcelain mechanical cabinet and extract its captive crossbar. Find the **shortest sequence of detent moves** that brings both ends out through the top. The cabinet and its inspection film are a controlled 3D simulation.

## Inspection

Use `/workspace/atelier.mp4`. Frame numbers here are zero-based.

* Frames 0–95 show one turn of a lacquer workshop model with the intended arrangement. The upper and lower turquoise diamonds in frame 0 mark the same vertical seam. There are 24 columns around the cylinder and eight courses from top to bottom. Read columns toward the right as viewed from outside at the front. The model turns to bring successive columns into view.
* Frames 96–391 show all 192 finished sectors in shuffled order. There are eight successive trays, each held for 37 frames. Each window in a tray follows one piece continuously from its convex painted face to its concave working face, with a rocking inspection of the relief. These are centered orthographic views. The gimbals pivot at the middle of the wall thickness on the central radius. Their rocking amplitudes vary by fixture. Keep every painting upright and outward.
* The rest is a separate cutaway demonstration. It shows the same kind of spindle descending through a short practice sleeve with the near wall removed. Its painting, cuts and motions are independent of the cabinet.

Each position keeps the **side of the scene occupied by the tower, number of tower roofs and number of bridge openings** in the model. The two artists drew these subjects independently. Ignore other details such as the sun, trees, viewing angle and boat. A subject can recur many times. Every part must be used once. In the completed lining, the depth of each channel mouth must match across every joint, including around the back. The lower edge has no through cuts. The only through cuts in the upper edge are one diametrically opposed pair.

## How the cabinet works

Each sector is 40 mm high, 40 mm along its outside arc and 9.6 mm thick, excluding raised decoration. On the inside, a three-by-three array of deep square pockets sits at the centers of equal subdivisions in angle and height. Straight axial and circumferential channels join neighboring pockets, with half lengths at sector edges. Channel and pocket width is about 5 mm. The lattice includes both shallow recesses (about 1 mm deep) and working cuts (about 3.5 mm deep). The round flowers are on the lands between channels.

The crossbar stays centered and horizontal. Its two rigid tips are 3 mm in diameter and engage about 2.2 mm into the wall. Both tips must stay in deep pockets or working cuts for the whole move. They cannot retract, lift over a shallow section, move diagonally or turn independently. The cabinet is fixed, the lid is off and there are no other obstructions.

Start at the lowest pocket level. One tip is at the first pocket column immediately **right** of the diamond seam, its partner exactly opposite. Each command advances both tips one pitch.

* `R` turns the crossbar one pocket column toward the next column on the right in the exterior reading direction. `L` is the reverse. Continue in that same circular order even around the far side.
* `U` lifts one pocket level and `D` lowers one. From the highest level a final `U` through the paired openings clears the lining and counts as one move.

## Answer

Write one UTF-8 JSON object to `/workspace/answer.json` with exactly one key `moves`. Its value must be a single nonempty string of uppercase `U`, `D`, `L`, `R` characters in execution order. Use one character per step, without spaces or run lengths. No extra or duplicate keys. The unique shortest successful sequence scores 1. Everything else scores 0.
