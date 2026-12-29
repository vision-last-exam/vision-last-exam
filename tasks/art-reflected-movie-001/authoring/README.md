# art-reflected-movie-001

A silent camera recording shows only the keyboard and trackpad of a partly closed laptop. This task asks for the source film and installment from spill light alone.

## Solvability Reason

In the submitted 1280 × 720 video, average blue minus green over the keyboard patch at x = 540–699 and y = 24–83, using zero-based pixel coordinates. Thresholding this trace yields six sustained pulses between 1.48 and 19.45 seconds, including one that continues through the large trackpad change near 5.7 seconds. Their spacing is consistent with reflected subtitle timing, and a separate reference comparison aligns all six onsets to the recorded film with a single offset and a maximum residual of 0.041 seconds. This establishes a measurable match to the known source.

## Ground Truth Provenance

I recorded a known film playing on Bilibili with the laptop partly closed and the display outside the camera’s view. I knew the title and installment from the playback selection. The submitted 36.93-second recording contains one video stream and no audio track. Only the original recording of the reflections is included. Independent timing measurements and a separately labeled, assisted comparison are documented for review.

Using a mean blue-minus-green threshold of 12 and a nine-frame minimum on the 29 fps recording gives onsets at 1.483, 4.069, 7.828, 11.897, 14.828 and 18.379 seconds. The assisted session reported film onsets at 189.70, 192.33, 196.08, 200.16, 203.08 and 206.58 seconds.

### Assisted comparison with web search

In [this shared ChatGPT session](https://chatgpt.com/s/t_6b3320ed64288191b486079b8e0fc024), I specified that the film was in Chinese and released in 2020 or later. ChatGPT was allowed to search the web and identified *The Wandering Earth 2* by matching the reflected light pulses to subtitle timings. This demonstration is separate from the scored offline trial below.

## Frontier Model Self-Evaluation

GPT-6.3 Astra xhigh · 2026-12-29 UTC · `web_search = 0` · `reward = 0` · 914.02 s · valid JSON · completed.

A fresh Codex CLI session received the submitted asset and instructions. Search and external connectors were disabled. Linux Landlock restricted file access and seccomp denied sockets for both local tools. The inference client stayed connected. The solver ran 39 commands and successfully received 32 image outputs. The 7200-second limit was inherited from the task.

At 02:41:40 UTC the solver ranked frame 700, about 24.14 seconds into the clip, as the largest change. It measured six possible subtitle intervals and attributed the transition to a scene in the first film. The title parsed correctly but identified the wrong installment. A separate assisted comparison used release-year and language hints plus external subtitle files. It is excluded from this score.

[Original tool calls, visible messages and answer](trajectory.md)

## Grading

The single `title` field must give the complete film title in Chinese or English, including its installment. The verifier accepts the specified equivalent numerals. The measured times are supporting evidence and carry no scoring tolerance. The verifier normalizes Unicode compatibility forms, case and whitespace. Scoring is categorical.

## AI usage disclosure

Codex assisted with audio removal, signal analysis, wording, the verifier, tests and this draft. A separate ChatGPT session explored matching reflection timing against external subtitle files. A separate model session performed the recorded self-evaluation. I set up the experiment, selected the playback source and recorded the reflections. I supplied the film label and described the hints in the separate demonstration.
