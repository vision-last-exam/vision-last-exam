# Blind pilot evaluation

Development experiment, 30 December 2026. Each solver received only the task statement, asset names and isolated access to the images. The Python process was offline (web_search = 0) with NumPy, SciPy, Pillow and OpenCV. The inference service received the prompt and any requested views. No references, feedback, repository access or inter-model exchange were provided. High effort requested where supported. These local trials used a custom Python loop, not the official leaderboard harness. Harbor oracle and nop were tested separately.

Each initial trial had up to eight replies, a nominal 26,000 generated tokens and up to four images per step, resized to at most 1,440 px on the long side. An independent retry after an unsuccessful delivery allowed ten replies and 36,000 tokens. Failures to deliver are reported separately. A dagger indicates provider usage above the nominal limit. The early Gemini dental run did not track completion_tokens correctly during execution. Totals are recomputed from provider receipts. DeepSeek returned a generic DeepSeek-Flash identifier. No particular leaderboard snapshot is inferred. The gateway lacked both exact leaderboard DeepSeek routes. Kimi reported a quota limit. Non-deliveries are excluded from accuracy.

Second pilot on the same acquisitions with a common aperture to remove missing-data fingerprints and separately permuted maps.

| Requested route | Attempt | Output tokens | Reward | Components | Missed items |
|---|---|---:|---:|---|---|
| gpt-6.3-astra | initial | 16748 | 1 | joint 8/8, map 8/8, pachy 8/8, profile 8/8 | None |
| gpt-6.1-sol | initial | 18340 | 0 | joint 6/8, map 6/8, pachy 8/8, profile 8/8 | E3, E5 |
| deepseek-v4.1-flash-1214 | initial | 12597 | 0 | joint 0/8, map 1/8, pachy 1/8, profile 1/8 | E1, E2, E3, E4, E5, E6, E7, E8 |
| gemini-4-neon | initial | 26111 † | 0 | joint 6/8, map 6/8, pachy 8/8, profile 8/8 | E3, E5 |
| MiniMax-M4 | initial | 21798 | 0 | joint 2/8, map 2/8, pachy 4/8, profile 4/8 | E2, E3, E5, E6, E7, E8 |
| claude-opus-5-6 | initial | 25519 | N/A | budget | N/A |
| qwen4-max | initial | 14068 | N/A | gateway quota | N/A |
| gpt-5.6-sol | initial | 5031 | 0 | joint 0/8, map 1/8, pachy 3/8, profile 1/8 | E1, E2, E3, E4, E5, E6, E7, E8 |

The map, pachymetry and record columns count assignments independently. A correct record does not establish all the map correspondences.
