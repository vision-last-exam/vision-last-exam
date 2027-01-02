# AI-use disclosure and human sign-off status

*Updated 2026-12-31.* Claude Opus 5.5 (Claude Code, on siai-0) did the final evidence integration: it added
`full_task_20261231/`, updated the policy documents and PR body, rebased onto VLE main `4bdf83b`, and re-ran the
validator, Harbor oracle/nop and verifier robustness checks. The two full-task frontier self-evaluations
(GPT-6-Astra via Codex CLI; Claude Opus 5.5 via Claude Code) were separate, independent agent runs on clean
task copies. They were not part of authoring.

- Task design, reference-model training/evaluation, packet files and this draft were produced with AI coding-agent
  assistance (Claude Code on the lab server during the 2026-12-27 feasibility round; DeepSeek coding agent and
  local/root shell assistance on 2026-12-28, after the lab server went offline). All numbers in this packet come
  from commands actually run; raw logs/scores are in `authoring/`.
- The human submitter (Henry H. Shen, Stevens Institute of Technology) is responsible for the final PR text,
  authorship/credit, co-author consent, and confirming Mahler-lab scope. The recorded submission-order
  authors are Henry H. Shen (first) and Simon Mahler (second; dataset creator/data provider; Stevens
  Institute of Technology, `smahler@stevens.edu`). As of 2026-12-29 nothing had been pushed or posted; on 2026-12-31 the human approved submission.
- Prior related work disclosure: the underlying 2026-12-14 sexing reanalysis (S1–S5; GoogLeNet overnight) and the
  2026-12-27 feasibility round (V1 blind probes, V2/V3 ResNet18 tests) are prior work by the same group on the
  same public dataset; all are retained in `authoring/prior_feasibility_20261227/`. The task is a new benchmark
  item, not a published task elsewhere; no other benchmark/RL dataset receives it while under VLE review.
- No vendor-written benchmark/task material; no undisclosed conflict of interest. Source dataset authors are
  credited in NOTICE; their endorsement is not implied.
- Human sign-off (2026-12-31, Henry H. Shen) confirmed:
  - author order 1. Henry H. Shen, 2. Simon Mahler, with no additional authors;
  - "Allow edits by maintainers" checked;
  - this AI-use disclosure and the human-ownership statement;
  - approval to open the PR.

  The human submits and owns the PR.
- Final-V3 frontier self-evaluation is completed and disclosed in FRONTIER_BLINDS.md §5 and
  `authoring/final_v3_blind_20261230/`: local Antigravity/Gemini pro returned a valid answer on the query-only
  blind kit at 2026-12-30 07:02:06 CST, scoring 1/5 pairs correct, reward 0 (metadata
  `API_PROVIDER_GOOGLE_GEMINI` / `MODEL_PLACEHOLDER_M562`; not OS-airgapped, no web tool observed). Earlier
  infrastructure failures (Claude no credential, Codex OAuth 403, initial hub unavailable) were not model
  failures and are not counted. Prior Claude/GPT 6/16 probes are diagnostic single-egg evidence only.
- Full-task self-evaluations (2026-12-30 13:33 EST, `full_task_20261231/`): GPT-6-Astra 5/5, reward 1 (pass);
  Claude Opus 5.5 3/5, reward 0. The overall record is 1 pass and 2 failures, disclosed in the PR body.
