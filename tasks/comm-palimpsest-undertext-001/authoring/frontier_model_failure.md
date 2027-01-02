# Historical full-line trial: comm-palimpsest-undertext-001

**Claude Opus 5.6, effort xhigh: reward 0.** Historical full-line run only. Same media, superseded prompt and verifier. The two exact targets were both present in the blind answer.

## How the run was set up
- **Harness.** Claude Code CLI, `claude -p --model claude-opus-5-6 --effort xhigh`, with web search and web fetch disabled (no web tool calls in the log).
- **Sandbox.** A macOS sandbox profile blocked the task sources, reference files and transcripts.
- **Workspace.** It held `instruction.md` and the 16 band PNGs, with `/workspace/` paths rewritten to `./`. There was no verifier and no reference.
- **Tools.** Python with numpy, scipy, Pillow and OpenCV.

## Result
- The run finished normally: 93 turns, 89 tool calls (21 Bash, 68 image reads), USD 6.82. The answer was written after 32 min. The process then waited about 19 min on a stalled API request before its closing message, so the logged duration is 50.9 min.
- `answer.json` was well formed. It is in this folder, together with the verifier's `report.json` and `run_summary.json` (every tool call, plus the final message).

| line | reference | answer | edits | allowed |
| --- | --- | --- | --- | --- |
| L2 | σαντας ψηφίσασθαι ἃ ἂν δοκῆι βέλτιστα εἶναι τῶι | οὐκ ἔστ' ἀποψηφίσασθαι τοῦ συνδίκου δὲ τὸ πρᾶγμα ἔστι | 26 | 4 |
| L3 | παιδί καί μοι λέγε τούτους τοὺς νόμους ΝΟΜΟΙ | ἔπειτ' οὐδ' ἐκεῖνοι ἔλεγον τούτους πεισομένους καὶ ἐγὼ μὲν | 25 | 4 |

## Why it failed
- **The method was right.** It masked the overtext, trained a linear discriminant for the erased ink, and zoomed into every part of both lines.
- **Some words were read correctly without any reference:** ψηφισασθαι (10 letters) on L2, and τουτους (7 letters) on L3. These letters are therefore recoverable from the images.
- **The rest was misread.** It turned partial strokes into a different, fluent Greek sentence. It rated `το πραγμα` on L2 and `εκεινοι ελεγον` on L3 as "fairly secure", and both are wrong. On L3 it missed the two dots and the heading ΝΟΜΟΙ in capitals, which are among the clearest marks on the line.
- **It was unsure of the result.** Its closing message calls the answer "a partly conjectural reading" and doubts that both lines are within the limit.

The prompt was not ambiguous and the format was not the problem. The failure is in telling faint letter shapes apart.

## Text-only baseline
Given the prompt with no images, Opus 5.6 wrote a later passage of the same speech and scored 0 (34 and 31 edits). Its answer is in `../baselines/text_only_opus-5.6_answer.json`.

## First version of the task
On the earlier leaf (137r-136v, three lines, exact match) Opus 5.6 xhigh also scored 0. That run is no longer used as evidence, because the leaf was replaced (see `provenance.md`).
