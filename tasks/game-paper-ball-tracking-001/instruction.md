Watch the silent video `/workspace/input.mp4`. It contains five independent rounds of a three-cup shuffle. A black title card with white text marks the start of each round, from `round1` through `round5`.

At the start of each round, the player covers a crumpled paper ball with one of three upside-down cups. The ball stays under that same cup. During the shuffle, a fixed gray mask hides everything inside the cup area. Use the forearm movements visible around the lower edge and the clear views before and after the shuffle to make your best prediction.

Where is the ball at the end of each round? Use the viewer's perspective and the last clear view of that round. Rank the three cups by the horizontal positions of their centers, even if they are slightly staggered vertically. Report `left`, `center`, or `right` for the cup covering the ball.

Write a single UTF-8 JSON object to `/workspace/answer.json` as a regular file of at most 4,096 bytes. Use exactly one key, `rounds`, with an array of five strings in playback order. Replace each placeholder below with one of the three exact lowercase labels. Labels may repeat.

```json
{
  "rounds": ["<round1>", "<round2>", "<round3>", "<round4>", "<round5>"]
}
```

You earn **1** only if all five positions are correct. Any incorrect position, missing file, invalid format, duplicate key, or extra field scores **0**. There is no partial credit.
