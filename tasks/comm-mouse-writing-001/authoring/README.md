# Handwriting from mouse motion and clicks

Give the solver only `instruction.md` and `environment/assets/input.mp4`. The task belongs to D11 Human Communication and III. Super-Decoding. Freehand mouse input requires separating drags from repositioning, correcting for camera motion and interpreting the direction of a device held at an angle. The two black side buttons serve as tracking features. The index finger operates the left button.

## Sources and labels

The contributor recorded the three clips in `mouse-writing/` and supplied the transcriptions. The completed writing visible near the end of each unmasked source agrees with the supplied labels, with line breaks replaced by spaces. Frame numbers below are zero-based and inclusive in the merged video.

WBChe licenses the edited video `environment/assets/input.mp4` under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original unmasked recordings are excluded from the submission.

| Card | Original | Card frames | Footage frames | Button holds | Transcription |
| --- | --- | ---: | ---: | ---: | --- |
| round1 | round-1.mp4 | 0–59 | 60–434 | 18 | vision last exam |
| round2 | round-2.mp4 | 435–494 | 495–772 | 10 | benchmark |
| round3 | round-3.mp4 | 773–832 | 833–1259 | 16 | chatgpt claude |

## Solvability

The lower right of the released video shows the mouse shell and a stationary logo on the red pad, and the audio contains distinct press and release transients. Track the first dark side button relative to the logo to remove camera motion, then pair the audio peaks to select the intervals when the pointer draws. A fixed linear transform per round corrects for foreshortening and mouse orientation, and a large leftward return between strokes separates lines. The stroke shapes, dots, crossbars and reading order support an exact transcription even though pointer acceleration distorts the spacing.

## Reproduction

Run the commands from this task directory. The media scripts require FFmpeg with libx264, ffprobe, DejaVu Sans, Python, NumPy, OpenCV, Pillow and SciPy. Use a new output path when rebuilding.

```bash
python3 authoring/build_video.py /path/to/mouse-writing /tmp/input.mp4
python3 authoring/reconstruct.py environment/assets/input.mp4 /tmp/strokes.png
python3 authoring/test_verifier.py
```

The builder keeps the 1,080 original frames in order at 30 fps and adds three silent 60-frame cards. It fits the display edges in each frame and covers the screen with a 15-by-10 tile pattern derived from that round's blank opening frame. The pattern remains fixed in screen coordinates to prevent ink from changing tile averages. The builder removes source tags, preserves the audio start offset, adjusts the sample rate for the small frame rate change and raises the quiet audio by 16 dB.

The reconstruction script reads only the masked video. It plots the tracked motion during each hold, marking the inferred press in orange. It estimates the camera transform and click alignment using parameters tuned with the source labels available. The plot is a check on the surviving cues. The reference oracle writes the verified transcription directly.

The verifier tests cover the reference answer, an empty workspace, all six answer permutations, transcription errors, normalization, the 4,096-byte boundary, malformed JSON and file types.

## Frontier model self-evaluation

On 1 January 2027 (UTC+8), OpenAI GPT-6.3 Astra (xhigh, Codex 0.180.0) passed the audiovisual task. Two fresh sessions each submitted once without the authoring conversation or verifier feedback. The unmodified `tests/test.sh` accepted both submissions as valid JSON and reproduced the following results on replay.

| Task inputs | Elapsed | Exact rounds | Reward |
| --- | ---: | ---: | ---: |
| Instruction and masked video with audio | 151.6 s | 3/3 | 1 |
| Instruction alone | 15.8 s | 0/3 | 0 |

The video solver used template matching to track the mouse's side buttons relative to a fixed patch of keyboard. After high-pass filtering the audio it paired 88 click transients into 44 holds. It corrected the orientation of the trajectories and plotted only motion during the holds. The resulting plots show [18 strokes in round 1](frontier/round1.png), [10 in round 2](frontier/round2.png) and [16 in round 3](frontier/round3.png). The solver reported uncertainty about the apparent gap between “chat” and “gpt” and used the conventional single-word spelling.

The screen mask hides the written characters, and the same mouse moves both during and between strokes. The reconstruction shows how the two modalities resolve these ambiguities in this recording. One successful trial gives no estimate of the general pass rate.

**Isolation and limitations.** Analysis ran under Bubblewrap with only loopback available. The outer Codex host had network access. Review of all 15 tool calls found zero web searches (`web_search = 0`), external lookups or reads of the answer key, verifier, authoring files or original videos. Two early output redirections wrote temporary analysis scripts in the host working directory. The solver then recreated and ran the scripts inside the isolated workspace. Both sessions could see a host project name containing the words of round 1. That potential hint limits the interpretation of round 1 even though the control missed it.

See [frontier.json](frontier.json) for the frozen file hashes, both predictions, execution settings and verifier results. After the trials the contributor confirmed original authorship and authorized CC BY 4.0 distribution of the edited video. Only the provenance and license fields in `task.toml` changed among the hashed files.

## Checks for shortcuts

The workspace contains a single MP4 and no auxiliary files with coordinates, timestamps or labels. The instruction-only control therefore also covers the metadata-only input described in §4.1 of the task design guide.

Run `python3 authoring/check_shortcuts.py /usr/share/dict/american-english` with FFmpeg, NumPy, SciPy and the Debian `wamerican` word list. This script tests three timing baselines without decoding video frames. It takes peaks from either the audio waveform or the sequence of packet sizes, pairs them in time order and uses long gaps to infer word breaks. A character bigram model and approximate stroke durations produce text for each round. The script computes all guesses before invoking the task verifier.

| Signal | Paired peaks by round | Correct rounds | Reward |
| --- | --- | ---: | ---: |
| Audio waveform | 18, 10, 16 | 0/3 | 0 |
| AAC packet times and sizes | 19, 14, 20 | 0/3 | 0 |
| Video packet times and sizes | 18, 13, 21 | 0/3 | 0 |

The audio baseline recovered all three stroke counts. Timing alone leaves the direction and shape of each stroke ambiguous. These are specific heuristic checks, separate from the Codex trials. See [shortcuts.json](shortcuts.json) for the guesses, format checks and dictionary hash.
