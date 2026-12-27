# Authoring record — geo-coastcam-seastate-fewshot-001

Final task submission for Vision's Last Exam, formulation F. Rebased and verified on current upstream main `81a66303fcff3117163111497158fa69c49dcbb6` (2026-12-27 local finalization; prior base2ec26f6). Ready for Henry's review; no external push has been made.

Authors: **Hanyue Shen, Yonghui Shi, Tianze Guan, Youya Wang, Raju Datla, Mahmoud Ayyad** — all Stevens Institute of Technology. Corresponding authors: **Hanyue Shen, Mahmoud Ayyad, Raju Datla**. AI disclosure and author record: `AUTHORS.md`. The submission packet contains the final PR description and title.

Read in this order:
1. `STATUS.md` — final readiness, evidence summary, remaining human actions.
2. `RESULTS.md` — all calibration attempts A–E + final F flagship/trained/chance results.
3. `FLAGSHIP_FAILURE_F.md` — required read-only flagship runs and failure attribution (both models fail3/3).
4. `AUTHORS.md` — six authors, three corresponding authors, Stevens affiliation, verified emails, AI disclosure.
5. `PROVENANCE.md`, `PRIVACY_AUDIT_F.md`, `evidence/USGS_RSCC_LICENSE_FAQ.md` — source, objective buoy ground truth, license, privacy.

Evidence directories:
- `evidence/flagship_F/` — raw Opus5.6 results, GPT6.3 responses/logs, summary, tool audits.
- `evidence/privacy/` — detector settings, detections, logs, adjudication sheet/zooms/script.
- `evidence/harbor_F/` — Harbor oracle/nop results and logs.
- `evidence/text_only_baseline/` — no-image flagship baseline0.
- `evidence/upstream_docs/` — current main docs/templates/validator snapshot.
- `evidence/PROTOCOL_C.md` + `AMENDMENTS_C.md` + provenance CSV — original selection and privacy amendment; `PROTOCOL_F_EXACT.md` frozen final formulation.
- `evidence/SHA256SUMS.txt`, `official_validator_F.txt`, `verifier_unit_tests_F.txt`, `variant_D_E_metrics.json` and per-variant metrics.
- `code/` — selection/bundle/scoring/baseline scripts, reader prompts/wrappers, verifier edge tests.

Task files outside authoring: `task.toml`, `instruction.md`, `NOTICE`, `environment/Dockerfile`, `environment/assets/` (33 JPEGs,4.1 MiB), `tests/{evaluate.py,test.sh,gt.json}`, `solution/solve.sh`.
