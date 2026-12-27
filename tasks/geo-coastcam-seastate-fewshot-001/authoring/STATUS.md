# Submission status — final, ready for Henry's review

**Status: READY FOR HENRY'S FINAL REVIEW.** The task is complete on the current upstream main (`81a66303fcff3117163111497158fa69c49dcbb6`), rebased from the prior final packet base `2ec26f6d…`. No external push, PR, comment, upload, or contact has been made.

## Submission summary
- Task: `geo-coastcam-seastate-fewshot-001`; final formulation F, exact all-24 scoring, 33 assets/4.1 MiB.
- Authors: **Hanyue Shen, Yonghui Shi, Tianze Guan, Youya Wang, Raju Datla, Mahmoud Ayyad**, all **Stevens Institute of Technology**. Corresponding authors: **Hanyue Shen, Mahmoud Ayyad, Raju Datla**. Hanyue Shen is submitter/pusher (`hshen14@stevens.edu`). See `AUTHORS.md`.
- AI disclosure: “This submission is prepared with the assistance of DeepSeek Harness (DeepSeek Flash coding agent), Anthropic Claude Code (Claude Opus 5.5 and Claude Opus 5.6), and OpenAI Codex (GPT-6 Astra and GPT-6.3 Astra).”
- PR title: `[Task] geo-coastcam-seastate-fewshot-001: few-shot sea-state grading from coastal camera images`
- Final PR body is in the submission packet (`PR_BODY_FINAL.md`) and includes the required Ground Truth Provenance section added on current main. VLE `AGENTS.md` says an agent-drafted PR should be opened as **Draft** and left unchecked for the human to verify; that is the expected submission mode.

## Evidence
- **Both flagship models fail all runs under exact F scoring.** Claude Opus 5.6 xhigh (`claude-opus-5-6`, firstParty): 3/3 reward0, each20/24, identical adjacent SMOOTH↔SLIGHT errors Q05,Q10,Q18,Q23. GPT-6.3 Astra xhigh (`gpt-6.3-astra`): 3/3 reward0 —18/24,20/24,18/24 — same boundary errors plus Q01/Q12 in two runs. All outputs valid exact-key JSON; read-only transcripts show no web/tool calls. See `FLAGSHIP_FAILURE_F.md`, `evidence/flagship_F/`.
- Reachable supervised baseline: best seed23/24 (.958); primary3-seed ensemble21/24 (.875); all27 seeds .75–.958. Random exact24 chance3^-24≈3.54×10^-12; MC20k pass0; constant0; text-only flagship baseline0. Physical signal is strong (20–23/24) while exact24 exceeds current models.
- Official F-era checks: validator PASSED0 warnings; Harbor0.31.0 oracle1.000/nop0.000; 23/23 verifier edge tests. The final metadata/authorship changes do not alter runtime behavior; validation was rerun on current main (see latest validation output in `evidence/`).
- Privacy: full-resolution YOLO11x person screen (264 passes) + YuNet face screen(231 passes), with all low-confidence hits adjudicated as birds/driftwood/waves/rocks; no identifiable people/faces/plates in final33. `PRIVACY_AUDIT_F.md` and `evidence/privacy/`.
- License: USGS CoastCam Unalakleet c1 via public CoastCam-SeaState v1; USGS RSCC DOI10.5066/P9M3NYWI FAQ confirms public domain/free redistribution with attribution; `source_license="CC0-1.0"` and `NOTICE`.

## Public-data status
All images are released public CoastCam-SeaState v1 frames used under their USGS public-domain status; they are not fresh prospective captures. VLE current main accepts open scientific/public datasets with exact license and attribution. Evaluation is airgapped; query names are neutral, timestamps/EXIF are stripped, and order is hash-shuffled. Pretraining exposure is possible for public data and is stated in the PR; benchmark evaluation remains independent and web-search-free. See `PROVENANCE.md`.

## Before the push
1. Henry/submitter reviews the final prompt, PR body, authorship and checklist; opens as **Draft** if using an agent-prepared description per `AGENTS.md`.
2. The three corresponding authors' emails are verified and included in the commit `Signed-off-by` trailers (Hanyue Shen, Mahmoud Ayyad, Raju Datla). The other three authors have name-only attribution; if formal DCO email trailers are desired, the submitter may supply their addresses. VLE docs do not require DCO.
3. No external action until Henry's approval. Old A–E calibration history remains in `RESULTS.md` and the frozen protocols; no results or assets changed in this finalization.
