# Blind pilot evaluation

Development experiment, 30 December 2026. Each solver received only the task statement, asset names and isolated access to the images. The Python process was offline (web_search = 0) with NumPy, SciPy, Pillow and OpenCV. The inference service received the prompt and any requested views. No references, feedback, repository access or inter-model exchange were provided. High effort requested where supported. These local trials used a custom Python loop, not the official leaderboard harness. Harbor oracle and nop were tested separately.

Each initial trial had up to eight replies, a nominal 26,000 generated tokens and up to four images per step, resized to at most 1,440 px on the long side. An independent retry after an unsuccessful delivery allowed ten replies and 36,000 tokens. Failures to deliver are reported separately. A dagger indicates provider usage above the nominal limit. The early Gemini dental run did not track completion_tokens correctly during execution. Totals are recomputed from provider receipts. DeepSeek returned a generic DeepSeek-Flash identifier. No particular leaderboard snapshot is inferred. The gateway lacked both exact leaderboard DeepSeek routes. Kimi reported a quota limit. Non-deliveries are excluded from accuracy.

Second pilot on distinct image IDs. Patient independence is unknown. Reader votes are observations of consensus.

| Requested route | Attempt | Output tokens | Reward | Components | Missed items |
|---|---|---:|---:|---|---|
| gpt-6.3-astra | initial | 18556 | 1 | joint 10/10, tile 10/10, pose 10/10, ridge 10/10 | None |
| gpt-6.1-sol | initial | 11788 | 0 | joint 7/10, tile 10/10, pose 9/10, ridge 8/10 | F05, F08, F10 |
| deepseek-v4.1-flash-1214 | initial | 15345 | 0 | joint 7/10, tile 10/10, pose 9/10, ridge 7/10 | F05, F07, F08 |
| gemini-4-neon | initial | 15990 | 0 | joint 7/10, tile 10/10, pose 9/10, ridge 8/10 | F03, F08, F10 |
| MiniMax-M4 | initial | 22276 | N/A | empty_response | N/A |
| claude-opus-5-6 | initial | 13610 | N/A | gateway quota | N/A |
| qwen4-max | initial | 0 | N/A | gateway quota | N/A |
| gpt-5.6-sol | initial | 0 | N/A | gateway quota | N/A |

Pose requires both tile identity and orientation. A boundary-only matching baseline can recover 8 to 9 of 10 poses, without a reliable estimate of the reader votes. The annulus can conceal useful evidence.
