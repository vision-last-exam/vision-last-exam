# Restore the festival fleet

A moving painting can exhibit 24 festival ships, one after another. Its four adjustable drives have lost their settings. Find a restoration that exhibits the fleet in the printer's portfolio, each picture once in any order, with the **fewest total setup clicks**.

The silent film `/workspace/theatre.mp4` is an original simulation. First comes a workshop indexing run (zero-based frames 0–451). Then come six pages of the portfolio, four designs per page. There are no missing or duplicate designs.

## Read the cabinet

Five coaxial vertical wheels pass behind the opening. Each carries 24 rigid miniatures spaced one pitch apart. You see only the tops of the wheels. At an indexed stop, one station on each wheel is at the crown and its miniature contributes to one composite ship. As you face the cabinet the five contributions are

* the hull with its carved figurehead on the right
* the pavilion with its instrument, at the stern on the left
* the aft sail (over the stern)
* the main sail (middle)
* the fore sail (toward the bow)

Each figurehead and each sail subject is either a crane or a carp. Each instrument is either a hanging bell or a round drum. These five choices, in their respective roles, completely define a design. The printer shows the vessel sailing the other way. Match by anatomy and function. Pose, pigments, proportions, individual trim and the rest of the scenery can vary freely. The apparent ship at any workshop stop need not be one of the designs.

## Workshop motion

All wheels start at indexed stops in frame 0. Each makes one complete turn during six strokes. A given wheel runs in the same direction throughout this test. On each wheel two strokes move three pitches each, two move four each and two move five each, in unknown order. No parts change wheels. The upper arcs can move in opposite directions. The camera moves slightly and the waves and small cranks have a separate drive.

For those using motion measurements, all wheels start a stroke at frames 8, 82, 156, 230, 304 and 378 and finish it 66 frame intervals later. Each indexing drive uses an ideal inline slider-crank. Its crank turns uniformly through half a revolution from one dead centre to the other, with a connecting rod 2.4 times the crank radius. Stroke by stroke, extension alternates with retraction. Which comes first can differ by wheel. Opposed clutches and gearing make the angular travel of the wheel proportional to the distance the slider travels in that stroke. The drive dwells between strokes.

## Show settings

Start again at the exact frame-0 register. Keep the hull there. At every subsequent change of tableau its top travels one pitch to the **right**. For each of the four other wheels choose

1. a collar offset, the number of pitches to move the **top of the wheel to the right** from its frame-0 position to set up the first tableau, from 0 through 23 inclusive
2. a clutch direction, either 1 for top travel to the right or -1 for top travel to the left by one pitch at each subsequent change

These signs are screen directions of physical motion. In particular, a rightward adjustment brings material from the left into view. The collar always uses rightward motion regardless of clutch direction. Count the first tableau and the next 23. Only indexed tableaux count.

The phase collars have separate one-way setup ratchets, operated one click at a time. A click advances one wheel by one pitch to the right. You cannot use the show drive to set up the first tableau. The cost is the **sum of the four offsets**. Clutch selections and changes of tableau cost no setup clicks. Among all exact restorations the minimum-cost setting is unique.

Write `/workspace/answer.json` as one JSON object with the sole key `"settings"`. Its value must be an array of four `[offset, direction]` pairs in the order **pavilion, aft sail, main sail, fore sail**. Use JSON integers only. All four pairs must be correct for reward 1. Other answers, duplicate keys and malformed files receive 0.
