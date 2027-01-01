# Blind evaluation

## Final inputs

Six independent Codex sessions received byte-identical copies of the final prompt and two media files. Each had its own directory and no authoring conversation, reference solution or score feedback. Local code execution and full frame and audio inspection were allowed for up to 30 minutes per attempt. All six reported using only the supplied task data and no web access (`web_search = 0`). Separation relied on trial instructions and dedicated folders. These were local runs on a shared machine without an airgapped container.

GPT-6 means the default Codex model as identified in those sessions, with no more precise deployment ID available. Terra denotes the explicit launch selection `gpt-6.1-terra`, even when a solver knew only its family name. Each run returned a single JSON prediction. All submissions parsed successfully. The figures describe these attempts, with no claim of a population estimate or a measured human limit.

| Trial | F /5 | D /5 | S /5 | Times /10 | Complete cycles | Reward | Missed pickups |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [GPT-6 A](trials/gpt6-a.json) | 5 | 5 | 5 | 10 | 5/5 | 1 | None |
| [GPT-6 B](trials/gpt6-b.json) | 5 | 3 | 5 | 8 | 3/5 | 0 | P2, P4 |
| [GPT-6 C](trials/gpt6-c.json) | 5 | 5 | 5 | 10 | 5/5 | 1 | None |
| [Terra A](trials/terra-a.json) | 3 | 2 | 1 | 1 | 0/5 | 0 | P1, P2, P3, P4, P5 |
| [Terra B](trials/terra-b.json) | 0 | 0 | 5 | 7 | 0/5 | 0 | P1, P2, P3, P4, P5 |
| [Terra C](trials/terra-c.json) | 0 | 0 | 2 | 2 | 0/5 | 0 | P1, P2, P3, P4, P5 |

An entire row requires three correct links and both start times within the inclusive 70 ms tolerance. Time counts compare the two predicted numbers per pickup with its recorded numbers, independent of link correctness.

| Trial | P1 | P2 | P3 | P4 | P5 |
| --- | --- | --- | --- | --- | --- |
| GPT-6 A | OK | OK | OK | OK | OK |
| GPT-6 B | OK | D tD | OK | D tD | OK |
| GPT-6 C | OK | OK | OK | OK | OK |
| Terra A | F D S tP tD | D tD | S tP tD | F D S tP tD | S tP tD |
| Terra B | F D | F D tD | F D | F D tD | F D tD |
| Terra C | F D S tP tD | F D tD | F D tD | F D S tP tD | F D S tP tD |

F, D and S mark wrong flight, placement and audio IDs respectively. tP and tD mark pickup and placement time errors above 70 ms. Per-attempt numbers and absolute errors are available with `python3 authoring/replay.py`. The adjacent text files are the original solver notes. References in them to scratch scripts describe the original sessions. The archive preserves the locked predictions and notes for scoring. The separate reference replay is in `solution/align.py`.

Terra B found all five microphone links and seven of ten start times, yet missed every flight and placement ID. In particular, a plausible short feature match can exchange two tightly folded pouches. Compare P1 and P3 with F3 and F1 at full resolution. Recovering a few sharp sound peaks does not establish the whole visual chain. The fixed observations in the reference replay were made with author access and do not count as blind successes.

## Controls and earlier pilots

- On the final release, prompt-only, container-only, audio-only and compressed packet size plus sound probes all scored 0. The 24 SIFT and motion-alignment configurations all failed. The best complete count was 1/5. Even with the visual chains supplied, the tested global frame-difference control gave 2/5. These results cover the specified controls.
- An earlier two-window pilot was solved 5/5 using nearby context. A flight-window pilot with a disclosed gap inventory gave 3/5, 5/5 and 5/5. The 3/5 run interchanged the sound and gap of P1 and P4. The inventory was removed because its one-use rule could substitute for timing evidence.
- On a subsequent wide time-estimation pilot the three results were all 5/5. One solver used a 29-frame refresh pattern. Fixed-rate intra coding alone left source-level artifacts, and the next three results were 3/5, 5/5 and 5/5, with P3 and P5 missed in the first run. The shorter, tighter field with the first noise filter gave three 5/5 results. The final noise filter protects pixels that change in any color channel.
- The immediately preceding framing gave GPT-6 results of 5/5, 5/5 and 3/5 (P2 and P4 interchanged the placement), and Terra results of 1/5, 0/5 and 2/5. A blind solver identified a shared camera shift. Sorting that shift recovered every visual link for 10 of 21 registration settings. Independent fixed subpixel crop origins reduced this to 0 of 21, with at most one complete visual chain. Only framing changed for that last check. The timestamp target, trials included, waveform, timing tolerance and problem statement stayed fixed. New blind runs on the final video are the only rows in the table above.
