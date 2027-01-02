# Blind pilot evaluation

Development experiment, 30 December 2026. Each solver received only the task statement, asset names and isolated access to the images. The Python process was offline (web_search = 0) with NumPy, SciPy, Pillow and OpenCV. The inference service received the prompt and any requested views. No references, feedback, repository access or inter-model exchange were provided. High effort requested where supported. These local trials used a custom Python loop, not the official leaderboard harness. Harbor oracle and nop were tested separately.

Each initial trial had up to eight replies, a nominal 26,000 generated tokens and up to four images per step, resized to at most 1,440 px on the long side. An independent retry after an unsuccessful delivery allowed ten replies and 36,000 tokens. Failures to deliver are reported separately. A dagger indicates provider usage above the nominal limit. The early Gemini dental run did not track completion_tokens correctly during execution. Totals are recomputed from provider receipts. DeepSeek returned a generic DeepSeek-Flash identifier. No particular leaderboard snapshot is inferred. The gateway lacked both exact leaderboard DeepSeek routes. Kimi reported a quota limit. Non-deliveries are excluded from accuracy.

Third design pass on the same eight subjects. The switch to CD4 followed a CD45 alignment problem in the second pass. No cases were removed.

| Requested route | Attempt | Output tokens | Reward | Components | Missed items |
|---|---|---:|---:|---|---|
| gpt-6.3-astra | initial | 6702 | 1 | joint 8/8, tile 8/8, pose 8/8, percent 8/8 | None |
| gpt-6.1-sol | initial | 4832 | N/A | api_error | N/A |
| gpt-6.1-sol | retry | 0 | N/A | gateway quota | N/A |
| deepseek-v4.1-flash-1214 | initial | 25640 | N/A | empty_response | N/A |
| deepseek-v4.1-flash-1214 | retry | 5135 | N/A | gateway quota | N/A |
| gemini-4-neon | initial | 17961 | 1 | joint 8/8, tile 8/8, pose 8/8, percent 8/8 | None |
| MiniMax-M4 | initial | 16723 | N/A | gateway quota | N/A |
| claude-opus-5-6 | initial | 23786 | N/A | gateway quota | N/A |
| qwen4-max | initial | 0 | N/A | gateway quota | N/A |
| gpt-5.6-sol | initial | 0 | N/A | gateway quota | N/A |

Pose requires tile, angle, magnification and centre together. The percent column evaluates the signal measurement separately. A field can be registered within tolerance while its near-keratin percentage still misses.
