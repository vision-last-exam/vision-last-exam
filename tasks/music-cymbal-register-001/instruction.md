# Restore the cymbal session

The sound editor has a camera wall and a mono listening mix from a percussion session. The edit log is missing. Recover which takes were muted, where the others went, the order in which they enter the mix and the synchronization offset of each panel.

## Recordings

* `/workspace/wall.avi` has 240 silent frames at 30 fps. The 1024 × 384 picture is a grid of three rows and four columns without gaps. Each panel is 256 × 128 pixels. Number the panels 1 through 12 in reading order. Each panel shows four consecutive **takes** of 60 frames each.
* `/workspace/room_mono.wav` is 22,050 Hz mono PCM. It has four consecutive **slots** of 44,100 samples each, numbered 1 through 4. Each slot contains nine overlapping takes with distinct starting attacks.

The 48 takes are different physical trials, each shown once. Some show a pair of hand-held cymbals and others a suspended stand cymbal played across forceful bright strikes, soft swells, rolls and damped chokes. A gesture can produce several closely spaced contacts, later strikes or damping. Treat each take as one unit. The camera views have been cropped, scaled and sometimes mirrored. The mix uses independent gains and simulated room reflections.

## Edit rules

Each panel supplies exactly three takes to **three different slots**. Its remaining take is muted. Every slot receives one take from each of nine different panels. The three live takes within a panel may route to those three different slots in any order.

Each panel has one integer **delay** shared by its three audible takes. The twelve delays are all the integers from −6 through +5, each used by exactly one panel. Start time at zero separately in every take and slot. Picture time `t` in frames corresponds to direct sound time `t + delay` in its destination, with 735 audio samples per frame. A positive delay places the sound later. Cuts do not wrap around.

The **rank** is the order of the nine initial attacks within a sound slot, 1 for earliest through 9 for latest. Count the start of the first stroke of each take, ignoring any further contacts, echoes and later energy maxima. For precision the session measures where nonoverlapping 1/300-second window RMS first crosses 10% of that individual recording's peak window RMS (linearly interpolated between adjacent windows), shifted by its trim before mixing. Consecutive starts in each slot are more than two video frames apart. All starting attacks occur inside their respective picture and sound cuts.

## Submission

Write a regular UTF-8 JSON file at `/workspace/answer.json`, at most 65,536 bytes. Its only key is `"panels"`. The value is an array of 12 rows in panel order. A row starts with the delay, followed by four entries in **picture take order**. Use `[0]` for a muted take and `[slot, rank]` for a live take.

An illustrative single row is `[-3, [4, 6], [0], [1, 8], [2, 2]]`. Its first take supplies the sixth attack in slot 4. Its second take is muted. The direct sound of each live take is three frames earlier than the corresponding picture event.

Use only JSON integers for numbers. Duplicate keys are invalid. Reward is 1 if all 12 delays and all 48 take entries are correct, and 0 otherwise.
