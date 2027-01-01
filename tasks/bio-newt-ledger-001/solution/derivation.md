### Register and interpretation

The reference is the **recapture_id field in the archived [GCN-ID metadata.csv](https://zenodo.org/records/18000809)**. It is distinct from the identity folder field. This is a recovery exercise about that register. In particular the [BMVC workshop paper, p. 5](https://bmva-archive.org.uk/bmvc/2025/assets/workshops/MVCC/Paper_13/paper.pdf#page=5) describes 206 captures and reports no recaptures recorded across dates. Those statements cannot be used as the CSV grouping. The CSV has 1,232 image records, 207 distinct identity values and 197 distinct recapture_id values. We do not know the history of the discrepancy, whether surveys map one-to-one to dates or whether these are independently tagged animals. Do not use this exercise to estimate a biological population. No source label is changed to match a visual judgment.

Every row in an identity folder has one consistent survey and registry identifier. Every registry group has at most one encounter per survey. All 207 folders enter. Use the first and last filename in each folder among the frames with a supplied foreground mask, applying it before reorientation. The numbering is a random permutation. The survey margins are sums over the registry, derived before assembly of the visual solution.

The margins add to 19 visits. Collapsing all repeated encounters must save 207 − 197 = 10 records, hence there are nine groups of size at least two, with just one encounter beyond the eighteen required. The partition must have eight pairs and one triple. For example, survey 7 contributes only E120 and must be represented, but there are many candidates for its partner. Surveys 1 and 5 can be set aside.

### Visual collation

Start from the orientation of the speckled throat and the taper into the tail. Straighten the trunk mentally or by sampling a curved midline. Compare blotches between the limb pairs. Follow the order and connectivity of islands and bars, using the other photograph when a reflection crosses a landmark. The center can stretch considerably more than one flank on a bend. The spot arrangement persists despite this distortion. Ignore bubbles and mesh.

| Encounters | Survey history | Checks against the photos |
| --- | --- | --- |
| 016, 079 | 2, 3 | Rotate 016b half a turn. The compact round islands near the throat give way to alternating elongated bars. |
| 025, 138 | 4, 6 | In 025b follow the inclined double mark below the throat to the branching transverse band in 138b. The trunk is sharply curved. |
| 045, 162 | 2, 4 | Use b views. The neckline has paired islands, then transverse teeth, then a large dark block low on the belly. |
| 072, 075 | 4, 8 | Rotate the horizontal view in 075a to align its head with 072a. Check the broad band across the belly, narrow bars and last small isolated spot next to the vent. |
| 077, 086, 102 | 2, 3, 4 | Invert 077. Match the split column near the neck and the comb of fine paired marks to 102. Continue through the same features in 086. These observations make one component. |
| 098, 176 | 2, 4 | Invert 176b against 098b. The thick central chain of squared islands extends well behind the front limbs. |
| 101, 163 | 2, 4 | Invert 101b. Note the shoulder crossbar followed by two columns of similar dark spots. Compare 163a and b around the glare. |
| 120, 178 | 3, 7 | Follow the curved centerline of 120b and compare the flanking round dots, large central islands and markings near the rear legs with 178. |
| 153, 173 | 2, 4 | Turn 153b head up. Compare the branching orange path, the large lateral lobes and broadening orange gap towards the base of the tail. |

An important competing reading is 031b with 038a. Their neck and ventral marks are very similar. The CSV gives them different registry identifiers. Including them would consume an additional slot in surveys 3 and 4. With 016–079 and 120–178 and the triple above, all three slots for survey 3 are taken. For survey 4 the four 2–4 pairs, the triple, the 4–6 and 4–8 pairs fill all seven slots. Simply calling every plausible match a revisit overfills both surveys. The target is the documented assignment. Whether these two images might depict the same biological animal is a separate question.

### The ambiguous cross-survey pair

Compare 092b with 112a. A heavy island below the throat, a second blotch and opposing notches on a broad orange field make this another credible candidate. They are **not** joined in the archive. There is no need to argue that an observer could reliably reject this match by sight. Just like 101–163, this pair would consume one encounter in survey 2 and one in survey 4. The full count of original image records is consequential here.

The worked solution checks all ten-edge subsets of the thirteen listed links, taking the transitive closure, counting each encounter once and deduplicating equivalent spanning trees of a triple. There are five ways to meet the survey margins on this shortlist. Choosing 092 and 112 instead of 101 and 163 gives 5 + 6 in place of 5 + 5, hence 117 photographs. Substitution for 098–176 or 153–173 also gives 117. Replacing 045–162 gives 114, since their files contain 5 and 8 photos. The annotated groups alone give 116. Exactly one grouping remains **on this visual shortlist**. That is a consistency check, not a proof of uniqueness over all images. The 188 singletons do not go in the answer. The visual annotations in the solution are explicit. The script does not automate recognition. The independent raw-data check joins every original image record back to its alias and recomputes the grouping, survey totals and history multiplicities.

Counting images is not sufficient by itself. Select nineteen encounters with the indicated margins and the photograph sum of 116. By dynamic programming on the coefficients for count and photo total within each survey there are 2,876,307,820,275,767,812,162 eligible subsets. For each one choose the triple across three distinct surveys, then fix one remaining encounter and recurse over all its cross-survey partners. This gives 83,825,280 partitions per subset, over 10²⁹ total. The calculations are in authoring/nonvisual.py.

### Reproduction

Use Python, Pillow, NumPy and OpenCV. Put Raw_Data.zip and metadata.csv in SOURCE.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python authoring/nonvisual.py environment/assets
    python solution/infer.py environment/assets

The comparison experiment tests 15,736 distinct cross-survey edges with all four view combinations. Compare the top eleven edges with the register under SIFT and ORB descriptor counts or geometric inlier counts at three ratio thresholds each. At most six of the eleven are recovered. Fifteen of 48 aggregate triangle rankings uniquely favor the correct triple. This diagnostic gives the ranking method the correct edge count and does not impose the survey margins. The triangle controls concern an easier subproblem. Identifying the only triple alone does not recover the other eight groups. No general claim is made about methods trained for this species.
