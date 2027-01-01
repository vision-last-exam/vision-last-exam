# Paper-ball shuffle review notes

Only `instruction.md` and `/workspace/input.mp4` belong in the solver's inputs. Keep these notes, the reference solution and the verifier private during evaluation.

## Recordings and labels

The five source clips came from the contributor's `trace-test/` directory. The playback order breaks a repeating answer pattern in source order. Each round starts with a two-second black card bearing its number in white. Only the shuffle has an opaque gray cover over the cup area. Frame ranges below refer to the merged video and are zero-based and inclusive.

| Card | Source | Footage | Gray cover | Initial position | Swaps | Final position |
| --- | --- | --- | --- | --- | ---: | --- |
| round1 | `round-2.mp4` | 60–724 | 210–681 | Center | 14 | Left |
| round2 | `round-4.mp4` | 785–1590 | 939–1529 | Left | 17 | Right |
| round3 | `round-1.mp4` | 1651–2646 | 1831–2580 | Right | 20 | Right |
| round4 | `round-5.mp4` | 2707–3520 | 2834–3492 | Right | 21 | Left |
| round5 | `round-3.mp4` | 3581–4320 | 3720–4263 | Center | 17 | Center |

To rebuild, run `python3 authoring/prepare.py /path/to/trace-test /tmp/input.mp4` from the task directory with a fresh output path. This requires FFmpeg with libx264, NumPy, Pillow and DejaVu Sans Bold. The script keeps all 4,021 original frames in sequence within their rounds and adds 300 title frames. It encodes silent H.264 at 1280 × 720 and 30 fps, so the 665 frames recorded at 30000/1001 fps play about 0.02 s faster.

Each cover stays fixed throughout the shuffle. Version 0.5.0 raises the lower edge in an arc to reveal more of the forearms at both sides. In round2 the center of the cover still reaches the bottom of the frame because a cup travels that far. The renderer overwrites every pixel inside the cover with neutral gray, including any part of the hands and forearms inside it. The unmasked openings show the placement, and the last frames show all three cups at rest.

**Answer provenance.** The contributor supplied the final positions for source rounds 1–5 in order as right, left, center, right, left. All five agree with the earlier frame-by-frame reconstruction. The verifier key in `tests/gt.json` follows the title cards in playback order. All clips end with the cups down.

The contributor authorized publication of the masked video on WBChe's fork for review. Permission for broader redistribution in the benchmark remains unconfirmed. The hashes in `frontier.json` record the evaluated files. Only the license field in `task.toml` changed among those files after the trials.

## Frontier Model Failure

OpenAI GPT-6.3 Astra (xhigh, Codex 0.180.0) matched **4 of 5 rounds** on version 0.5.0 and received **reward 0**. Its only error was in `round2`, where it chose `center` for a ball that finished under the `right` cup. The same model matched **0 of 5** in a separate prompt-only control. Both submissions passed format validation. The unchanged verifier requires all five positions to match.

Codex identified all five starting positions correctly. It tracked visible forearm motion and compared cup seams and rim contours before and after each shuffle. In `round2`, the ball started on the left and the player made 17 exchanges behind the mask. The original footage shows the hands crossing in frames 1248–1262 while the cups stay put. The actual swap follows around frame 1267. This illustrates why counting arm crossings can mislead a tracker, though the trial cannot pinpoint where Codex lost track.

Both Codex sessions had code execution enabled. Each started without the authoring conversation and submitted once without feedback. The video trial received only `instruction.md` and `input.mp4`, and the control received only `instruction.md`. The workspace contains no auxiliary metadata files, so the control also covers the metadata-only baseline. Solver commands ran in network-isolated workspaces on a network-enabled host. The tool audit confirmed `web_search = 0` in both sessions. [Evaluation records](frontier.json) include the exact submissions, file hashes and verifier reports.

## Evidence and limitations

The first second of each recording shows the ball below the row of cups, and the placement sequence identifies the cup covering it. Forearms and shadows sometimes remain visible outside the mask. Different grips and exchanges can take place entirely behind the cover. Whether these remaining cues uniquely determine all five answers has yet to be established.

The following pairs record exchanges observed in the original recordings. L, M and R denote the current left, center and right positions.

```text
round1  LR LM LR MR MR MR LR LM LM MR LR LM LR LM
round2  LR LM MR LM LR MR LR LM LM LM LM MR LR LM LR LM LR
round3  LR LM LM LM MR LR LM LM MR MR LM LR LR LM MR MR LM LM MR LR
round4  MR MR LM LR LM LM LM LR MR LR LM LM LM MR LM LR LM LM LM MR LR
round5  MR LM LM LM LM MR LM LR LM LR MR MR LR LM LR LM LR
```

The reference oracle in `solution/predict.py` locates the paper in each clear opening and replays the 89 exchanges annotated from the unmasked recordings. These annotations are private. An oracle pass verifies the recording order, labels and grading. It does not establish that the exchanges can be reconstructed from the masked video alone.

To check how each exchange affects the answer, replay each round once per annotated swap, omitting only that swap. The final position changes in 11/14, 14/17, 13/20, 18/21 and 8/17 cases respectively. This measures the effect of a tracking mistake within a round. It does not measure how often observers make such mistakes.

## Grading check

Run `python3 authoring/test_verifier.py` from the task directory. It exercises the shell verifier on all 243 valid arrays, invalid inputs and the file size boundary. Exactly one array earns 1, giving independent uniform guesses a pass probability of 1/243 (about 0.41%).
