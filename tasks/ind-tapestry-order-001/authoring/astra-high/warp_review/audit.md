# Audit of the B–U–G–H–J joins

**I would qualify this late sequence.** I find no competitive alternative under the supplied ongoing-build assumption. The strongest alternative is that J is just a failed setup before G. It fails on the woven surface itself. I would not rely on the resting tool, loose ends, apparent patch height or the white bobbin staying put.

This is a post-freeze adversarial check with the catalog order known. It is not an independent solve. I used no solver or trial data. I did not modify the package. The result is specific to these late joins.

## Reproduce

Run `python -B audit.py --assets /path/to/environment/assets` here, using NumPy, SciPy, OpenCV with FFmpeg and Pillow. For a new run copy the program to a scratch directory and always supply --assets. To reproduce the optional original-frame check also pass --tails pointing to the preserved last-second streams. An empty directory passed via `--tails` gives public-only results. `--quick` skips the sensitivity sweep. The code uses no solution files or labels. Its initial color localization and local baseline fit reuse the development method. The warp registration, exposure-order checks and traced yarn crossings are additional measurements.

See **steps.jpg** and **coordinates.csv**. Frame suffixes are zero-based. Thin bars on the enlarged photos mark the ends of exposed pale warp tips. The CSV gives their fitted native (x,y) pixel coordinates, the probe seed above each tip and warp 0 at its seed only. Treat the decimals as interpolation, not physical precision.

## Register by a fixed part of the weave

Number leftward from the first clearly free pale warp beyond the bottom-right tip of the sloping teal triangle. Start just above its crest and follow the bright stripes towards the white foundation. Warp 0 is the first stripe on the right that stays bright through the test region. In G0–6 and J0–2 the adjacent inner stripe drops to red 119–139 or lower, while the anchor stays at least 196. The older paired stairs farther down the slope are an independent registration check. In these same pictures the distance between the tips of 14 and 18 remains 9.5–11.25 px. The top profiles are local relative measurements at identified warps. There is no sort by the overall height of the cloth.

Let d(i) increase down the visible pale tip, subtracting the local baseline tilt. In the CSV, d20-19 means d(20) minus d(19). A reduction of this difference means that 20 is now covered farther up relative to its neighbor. An over-under change gives a reversal of the stagger of adjacent pale tips. Compare several pairs because a working strand can cross the probe before it reaches the finished fabric.

| Public exposure | d24−23 | d22−21 | d20−19 | d18−19 | d16−21 |
|---|---:|---:|---:|---:|---:|
| B4 | 4.5 | 5.25 | 4 | 4 | 9.25 |
| U1 | −3.25 | −5 | −3.75 | 2.5 | 7.75 |
| U4 | 4.5 | 2.75 | 2.75 | 6.25 | 10.75 |
| G0 | 5.25 | 3.5 | 3 | 6.5 | 11.25 |
| G5 | 4.5 | 3.25 | 4.5 | 7.75 | 11.25 |
| H2 | −4.25 | −4.25 | −3.75* | 7.5 | 9.25 |
| J0 | 4.5 | 4 | −1 | 5.75 | 13.25 |
| J1 | 4.5 | 4.25 | −0.75 | 6 | 13.5 |
| J2 | 4.75 | 4 | −0.75 | 5.5 | 11.75 |

*H2 is a return in progress. The working strand can affect the tip at 20. Use 21, 22 and 24 there, not a settled-state interpretation of 20.*

### What would have to change in the alternatives

- **Swap U and H, or put G before U.** At B3–5 the free length to the right is still behind warp 19 and passes in front of 18 onward. At G3–5 its last occluding warp is 21. In a 15-pixel-high strip through the exposed horizontal strand, the minimum of the local three-pixel peak red at warp 19 is 217–233 in B and 82–102 in G. Warp 21 remains bright at 201 or more in both. These six strips were centered by eye on the long visible thread (center rows recorded in crossings.csv). See crossings.csv and the numbered stripes directly below the free length in steps.jpg. U1 shows the opposite phase while the shoulder at 19 is still shallow relative to 18. Across U1 to U3–4 that shoulder gains a step. G0–6 already has it. H2 turns back with the newer step in place. Moving U after G or H requires uncovering 19 again relative to 18. The return phases do not have interchangeable entry states.
- **Put J before G, including between U and G as a withdrawn setup.** G retains the pronounced stagger at 20/19, whereas J has a flat or slightly reversed pair. The positions on the *other* side of that pair are diagnostic. The step d18−20 grows from 3.0–3.5 px throughout G to 6.25–6.75 in J. In both clips 24/23 and 22/21 have the same positive phase, and 14/18 remains on the fixed slope. Thus the difference is concentrated at the shoulder. J followed by G would require re-exposing warp 20, or extending the older slope out to the right while reproducing its steps. Merely dropping a bobbin, re-opening the warp or lifting the loose length does not do that.
- **Put J between G and H.** G leaves its feed to the right. H0 receives it and H2 shows the return to the left before it settles. J begins with free length on the left and opens another group. Even allowing a missed hand change, H2 still exposes warp 21 substantially below adjacent 22. In J the opposite tooth projects down, with 21 now covered. The 16-to-21 gap grows while 14/18 is stable. Reversing this would require both a missed traversal and the earlier 21 termination restored. Moving J still earlier has the same objection as J before G. These tests use the beginning of each phase, so partial excerpts do not require an arbitrary assumption that each clip is a completed pass.

### Checks and limits

On the 36 combinations per exposure of line offsets 8, 12, 16 px, red cut 130, 145, 160, 175 and anchor minimum 155, 170, 180, d20−19 stays +3.0 to +4.5 in G versus −1.25 to −0.5 in J. The 18-to-20 gap stays 2.75–3.75 versus 5.75–7.0. The 16-to-21 gap is 9–10 in H2 versus 11.75–14 in J. Across the same changes the 18-to-19 gap stays 2.25–3 in U1, 5.75–6.25 in U4 and 6–8 in G. These are sensitivity ranges on correlated views, not confidence intervals.

B2, U2 and H1 lack a reliable automatic registration. Loose yarn crosses the crest in U0 and H0. Those probes have warnings in public.csv and are not used to carry the decision. The smaller WebP end crops are useful for gestures but can have shadows, occlusions and insufficient warp contrast. I used only the full-size public MP4s for the reported tip comparisons.

**Supplementary check.** In the original last second of H, frames +7 through +9 after H2 show the 22/21 stagger reversing while 24/23 still has the old sign. By +24 and +25 both are positive, 20/19 is close to −1, and 18−20 is about 7. Thus the camera actually records the passage toward the state seen in J. See originals.csv and transition.jpg. This is the same camera. Several in-between probes fail under the moving yarn or hand. Do not treat them as exact step counts. No original-only measurement is necessary for the public G/J contrast.

The exclusions are physical inferences under the stated continuity, not a proof over arbitrary unrecorded reworking. If deliberate undoing, extra independent cycles or rebuilding the sloped shoulder between cuts were allowed, this argument would not guarantee a unique history. The obvious alternative of a mere adjustment within the depicted course requires none of those exotic assumptions to propose, but is contradicted by the specific warp exposures above.
