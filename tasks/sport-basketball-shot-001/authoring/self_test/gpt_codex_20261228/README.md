# Independent GPT self-test — 2026-12-28

- Tested task revision: `198b7557e96fe12a25559fb472daab92a73f3692` (PR #365, before adding these authoring-only artifacts).
- One independent Codex GPT subagent for this task, with no inherited conversation.
- Exact runtime model/version and sampling parameters were not exposed by the host. This is a supplementary **GPT-via-Codex** self-test, not a reproducible claim about a named flagship model/version.
- Only instruction.md and workspace assets were supplied; no GT, solution, authoring materials, source-repository links or other tasks were supplied. Input hashes are in input_manifest.json.
- No external requests were permitted by the solver prompt. This is instruction-level restriction, not OS-enforced network isolation; not a Harbor model-agent run.
- Result: **4/6 correct, reward 0**, valid submission (no evaluator error).
- Parent graded the saved answer with the submitted deterministic evaluator after the blind solver returned. No GT-based corrections or retries were requested.
- prediction.json is the raw final response file; observations.md is a public tool-action/observation summary, not private chain-of-thought or a complete exported tool transcript.
- Tools used are included where applicable. In task C, parent identified default AVFoundation seek tolerance as a decoder issue and supplied an exact-seek correction, without any GT feedback; the solver regenerated frames before its final response. The initial apparent frozen-video observation was withdrawn.
- This result establishes one model attempt's score only. It does not prove unique solvability, human-level difficulty, source rights or correctness of every GT label.
