# Gulls in flight

How many main food pieces are visibly carried away in flight in /workspace/scene.mp4? Track seven successive throws in this continuous silent recording (720 by 1280, 30 fps, 495 frames). Each throw launches one main chunk, sometimes with smaller crumbs. Follow the largest chunk from each release. Ignore crumbs, other airborne specks and items already held. A hand may only be partly visible. Do not infer events outside the image.

In release order classify each main piece:
- held — it visibly enters a bill and moves with the bird through a change of position or heading. A subsequent swallow counts. A momentary overlap is insufficient.
- dropped — it reaches a bill but separates and falls freely. If recovered in view, use the final visible outcome.
- exit — it leaves the frame without visible interception. A bird merely passing in front does not count.

For each held or dropped piece locate the first visible bill contact of the decisive encounter. Record the frame number (zero-based) and the center of the piece at that contact in original pixel coordinates (origin top left, x right, y down). Do not mark an earlier occluding bird. For exit use null.

Write a single UTF-8 JSON object to /workspace/answer.json with exactly these keys:
- "count" — integer number held.
- "outcomes" — seven lowercase strings in throw order.
- "contacts" — seven entries in the same order, each null or [frame,x,y] with integers in 0..494, 0..719 and 0..1279 respectively.

All outcomes and count must match exactly. All contacts must match within 2 frames and 40 pixels Euclidean distance inclusive. No floats, booleans, duplicate keys or extra fields. All conditions must hold for reward 1, else 0.
