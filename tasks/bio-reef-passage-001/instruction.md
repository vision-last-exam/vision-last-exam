# Fish passage log

Reconstruct traffic through a counting window in `/workspace/dive.mp4` (silent, 1920×1080, 30000/1001 fps, display frames 0–2100). Work offline using only the supplied data.

`/workspace/census.json` identifies 13 fish, A–M. Each `[frame, left, top, right, bottom]` gives one sighting inside the window. Coordinates are pixels from the top left, x rightward and y downward. Ignore unlisted fish.

Follow the **center of the tight axis-aligned box around the whole fish, including its tail**, not the head or brightest spot. Maintain identity through brief overlaps. Inside means **440 ≤ x ≤ 1340 and 360 ≤ y ≤ 900**. The gates are `L`, `R`, `T`, `B` (left, right, top, bottom).

For each fish, trace back to the entry that began the visit containing its sighting. Ignore earlier visits. From that entry forward, log every crossing:

- `IN`: first frame inside after being outside.
- `OUT`: first frame outside after being inside, even if it turns back.

Stop after **30 consecutive frames outside**, or sooner if the fish leaves camera view or the video ends. An earlier return starts another visit under the same ID and resets the outside count. No corner crossings or ties need resolving.

Write `/workspace/answer.json` (regular UTF-8 file, ≤64 KiB) as one JSON object with only the key `events`, no duplicate keys. Its value is an array of `[ID, direction, gate, frame]` rows, in **strictly increasing frame order across all fish**. The first three entries are strings as defined above; `frame` is a JSON integer, not a boolean, float or string.

To pass, give every event exactly once, in order, with exact labels. Each frame must be within **±3 frames** of the human reference and each visit length (OUT minus IN) within **±4 frames**, inclusive.
