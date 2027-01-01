### Reconstruct the microscope log

Use the whole-object and reverse views first to separate the openwork figures. Look for intersecting edges between views. A single ridge, or the rough color of the metal in the microscope, is a poor guide. Check the lip of each suspension eye against the rest of the casting. A narrow strip of relief can belong to a different depth than the polished surface behind it.

The following is a worked collation. The most useful witnesses are the paired sections of the punched bands (03 and 07), the joined hem features (19 and 20), the separating gap between legs versus a perforation in the metal (14 versus 12), and the unusual semicircular frame of H. They consume several slots before considering the least informative profiles.

| Field | Plate | Evidence |
| --- | --- | --- |
| 01 | D | Vertical teeth crossed by an irregular fracture at a projecting face margin. |
| 02 | D | Rounded broken lip with a rough recessed interior. |
| 03 | I | Round opening between a ridged bar and parallel punched strips. |
| 04 | F | Paired lugs, one containing a red-brown deposit. |
| 05 | C | Worn dark strip with fine crossing cuts beside a projecting gilded border. |
| 06 | B | Pinched silver reverse loop with a smooth lower lip. |
| 07 | I | Punched oblique strips touching a line of large ring stamps. Continue the edge of field 03. |
| 08 | D | Percussion fracture viewed along the cut edge, with a curved rim receding into blur. |
| 09 | I | Compact side eye beside a raised strip. |
| 10 | E | Broken lug at center of a broad reverse, crossed by parallel scratches. |
| 11 | D | Round aperture with a brightly rounded upper edge on a heavy projection. |
| 12 | B | Small lateral opening below a hem that rises at its left end and bears vertical grooves. |
| 13 | G | Lug in profile narrowed against the curve of the back of the head. |
| 14 | A | Two feet enclosing a broad opening under diagonal hem incisions. |
| 15 | D | Rounded chin with a convex tip below a projecting ridge. |
| 16 | F | Ribbed neck above large circles, bordered by coppery corrosion. |
| 17 | H | Continuous arched outer ring with crescent cuts on the band. |
| 18 | C | Strongly corroded reverse edge, a narrow rib at a perforation. |
| 19 | G | Two separated feet, with a sharp point and a fine wavy band below the skirt. |
| 20 | G | Angled flutes containing partly overlapping marks. The hem continues into 19. |
| 21 | H | Rounded central boss flanked by rays and a separately curved decorated arch. |
| 22 | H | Double mounting, an eye with the second lug visible in depth. |
| 23 | E | Tight field of open C stamps between diverging borders and a row of small notches. |

Distinguish the double eyes on F and H by the rough corrosion and red deposit on F, the yellow-metal finish and rounded backing on H. E has a conspicuously damaged mount. G shows free feet and a partly hidden lug behind the head. B has the corresponding eye above the lower opening and is seen on its reverse. I has a drilled opening crossing a band and a separate small projecting eye. In D2 and D3 inspect the open casting at the base of the head and the curvature of its chin. D is the only separate hollow head in the group. Fields 02, 08 and 15 have little context by themselves. Once anchored records fill the other capacities, they account for the rounded interior, the interrupted edge and the chin on that head. This last inference is about the whole register. There is no claim that every individual crop uniquely identifies its plate in isolation.

The allocation is **DDIFCBIDIEDBGADFHCGGHHE**. Capacities are A1, B2, C2, D5, E2, F2, G3, H3, I3. There are 23!/(2!⁴ × 5! × 3!³) capacity-compatible strings before using the photographs. The output is a single ledger. All positions are scored, without a swap allowance.

### Original catalogue and checks

The [BODY-POLITICS release](https://doi.org/10.5281/zenodo.17132665) contains 29 indexed microscope photos of ten objects. Define the attachment-bearing collection from the nine objects with a suspension-loop record in SMO5a. Include **every** field for those objects, not just the eleven loop views. The six records of the free-standing Rällinge figurine (O3) are outside the collection. All correspondences are from the original capture record. Material and size are taken from SMO4. No wear interpretation is graded. A–I are source objects 5, 6, 7, 1, 9, 10, 8, 2 and 4 respectively.

The builder starts with the documentation and locates the photographs. The independent check starts with each of the 29 photograph names, verifies its unique record in SMO5a, checks membership, resolves anonymous names and checks the order against the answer. The worked solution lists visual attributions and verifies the plates and counts. It is not an automatic classifier.

Four direct appearance controls obtain 1, 3, 3, 4 of 23. Twelve local feature baselines with constrained assignment get at most 9/23. These compare every field with all plates, choosing the strongest view per object before enforcing capacities. The local variants count SIFT or ORB matches at three descriptor ratios, with and without approximate similarity-transform agreement. These are controls on this one register, not bounds on more elaborate systems.

To reproduce, place SMO2, SMO3, SMO4 and SMO5a from the release in SOURCE. Use Python, Pillow, NumPy, SciPy and OpenCV.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets
