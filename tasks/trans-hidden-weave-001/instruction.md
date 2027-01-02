Two fixed cameras watch the same carriageway of a freeway. Vehicles pass camera A first. They then drive about 350 m that no camera shows, and pass camera B. On the hidden stretch some vehicles change lane and some overtake others. Find every vehicle that changed lane.

- `/workspace/camera_a.mp4` and `/workspace/camera_b.mp4` are silent, 10 frames per second, 640 x 208 and 640 x 256 pixels. Both start at the same instant, so time 0 is the first frame of each file.
- Only one carriageway matters, the one that fills most of both pictures. Its traffic moves from right to left.
- `/workspace/line_a.png` and `/workspace/line_b.png` are the first frame of each video with a magenta line drawn across the five through lanes. They are line A and line B. The numbers 1 to 5 mark the lanes. Lane 1 is next to the central reservation (lowest in the picture) and lane 5 is the outermost through lane.
- A vehicle passes a line when its front bumper reaches the line on the road surface. Its lane is the one that holds the middle of the vehicle at that moment.
- Ramps join and leave the carriageway between the cameras, so some vehicles pass only one of the lines.

Consider each vehicle that passes line A in lanes 1 to 5 between 2.0 s and 279.8 s and later passes line B in lanes 1 to 5. List those whose lane at line B differs from their lane at line A, and no others. What happened in between does not matter.

Write `/workspace/answer.json` in exactly this form, with one entry per listed vehicle, in any order:

```json
{
  "changes": [
    {"lane_a": <integer>, "time_a": <seconds>, "lane_b": <integer>, "time_b": <seconds>},
    ...
  ]
}
```

`time_a` and `time_b` are the times when that vehicle passes line A and line B, in seconds from the start of the videos. Each entry has these four keys and no others.

Scoring is pass or fail. To pass, your list must match the true list one to one: the same number of vehicles, each with the right `lane_a` and `lane_b`, and with `time_a` and `time_b` each within 0.5 s (inclusive) of the measured time. The true list comes from a survey that tracked every vehicle along the whole stretch.
