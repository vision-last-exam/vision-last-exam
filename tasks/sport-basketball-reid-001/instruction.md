# Basketball player correspondence audit from sparse spectator footage

A sports video analyst is preparing a possession-level tracking dataset from amateur basketball footage taken from the stands. The automatic detector has supplied a set of player proposals for each selected video frame, but proposal labels are reset independently at every frame and therefore do not identify players across time. Several players pass close to one another, partially overlap, or change appearance as they sprint and turn. Location alone is not sufficient to keep the tracks consistent.

You receive five separate short clips from the same basketball game. Each contains five equally spaced samples in chronological order. The first sample (frame 0) provides the anchor labels for that clip. Four following frames (frame 1 through frame 4) must be associated with the anchor identities. Clips are independent; do not try to assign the same real-world name or global player ID across clips.

All proposal data are in `/workspace/assets/proposals.json`. For each clip it gives five ordered frames. Each proposal contains a temporary label (capital letter), an image-space location in original camera pixels (x rightward, y downward), and a PNG crop filename in `/workspace/assets`. The crop contains actual low-resolution footage of the player's body, including jersey, shorts, shoes, pose and some neighboring pixels. Heads and possible overlapping head regions have been removed for anonymity. Every frame has exactly one proposal for each selected anchor player; the set of selected players is constant within a clip. The label assignment is arbitrary and independent across frames. The anchor labels identify the visible players in frame 0, not their names, teams or uniform numbers.

For each of frames 1 through 4 in every clip, determine the proposal label associated with each anchor player. The answer must be one-to-one in each frame. Write exactly `/workspace/answer.json` in this form, containing all clips and all anchor labels:
```json
{"clips":{"clip_01":{"frame_1":{"A":"C","B":"A","C":"B"},"frame_2":{"A":"B","B":"C","C":"A"},"frame_3":{"A":"A","B":"B","C":"C"},"frame_4":{"A":"C","B":"B","C":"A"}}}}
```
The shortened example illustrates the schema only. Actual clips contain nine or ten anchor players, all of whom require correspondence. Do not identify real persons by name.
