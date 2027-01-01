# Frontier model self-evaluation: geo-new-crater-001

**Claude Opus 5.6, xhigh: reward 0. It located 9 of the 10 craters.**

- **Setup:** Claude Code CLI, web search and fetch disabled, in a sandbox that blocked every file outside the task folder. One run, finished normally with a well-formed answer: 56 minutes, 258 tool calls, USD 26.13.
- **Prompt:** the supplied images and the same text. Two things changed afterwards: file paths now start with `/workspace/`, and the JSON example shows `<number>` instead of dummy values, followed by one sentence that restates the format rule.
- **Files:** `opus-5.6-xhigh/answer.json`, `report.json` (verifier output) and `run_summary.json` (tool-call log and final message).

## What it did

It registered each pair with dense optical flow, trained a small network to predict "after" from "before", and looked at places where the prediction failed. It then checked candidates by eye at high zoom. Nine answers are within about 1 pixel of the reference.

## What went wrong

In pair_01 it answered (452.5, 1454.0). The new crater is at (1111.3, 901.7), 860 pixels away.

- **What it picked:** an old dark hollow beside a bright boulder. It read this as "black, crater-sized shadow where 'before' shows flat ground". The hollow and the boulder are in the "before" image too, and in every other frame from 2012 to 2022 that we checked (`evidence/pair_01_timeline.jpg`).
- **What it missed:** a 5.3 m crater with a bright and a dark wall, on ground that is smooth in "before". The spot was 26th of 40 on one of its own candidate lists.
- **Cause:** a visual error. It did not match one feature correctly under opposite light. The prompt, the format and the time limit played no part. The model itself wrote that pair 1 was "less certain".

## How to read this result

This is a near miss. The task needs all ten craters, and one run suggests that a strong model finds most of them with about an hour of image analysis. Another run could pass.
