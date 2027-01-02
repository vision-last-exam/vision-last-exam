# Blind pilot evaluation

Development experiment, 30 December 2026. Each solver received only the task statement, asset names and isolated access to the images. The Python process was offline (web_search = 0) with NumPy, SciPy, Pillow and OpenCV. The inference service received the prompt and any requested views. No references, feedback, repository access or inter-model exchange were provided. High effort requested where supported. These local trials used a custom Python loop, not the official leaderboard harness. Harbor oracle and nop were tested separately.

Each initial trial had up to eight replies, a nominal 26,000 generated tokens and up to four images per step, resized to at most 1,440 px on the long side. An independent retry after an unsuccessful delivery allowed ten replies and 36,000 tokens. Failures to deliver are reported separately. A dagger indicates provider usage above the nominal limit. The early Gemini dental run did not track completion_tokens correctly during execution. Totals are recomputed from provider receipts. DeepSeek returned a generic DeepSeek-Flash identifier. No particular leaderboard snapshot is inferred. The gateway lacked both exact leaderboard DeepSeek routes. Kimi reported a quota limit. Non-deliveries are excluded from accuracy.

Initial runs used pixel-identical files before stripping the JPEG encoder comments on two images. The judge and instructions are unchanged.

| Requested route | Attempt | Output tokens | Reward | Components | Missed items |
|---|---|---:|---:|---|---|
| gpt-6.3-astra | initial | 23477 | 0 | joint 3/6, larger 6/6, eye 10/12, ratio 11/12, rows 46/48 | P1, P2, P5 |
| gpt-6.1-sol | initial | 17493 | 0 | joint 1/6, larger 4/6, eye 3/12, ratio 5/12, rows 34/48 | P1, P2, P4, P5, P6 |
| deepseek-v4.1-flash-1214 | initial | 20046 | 0 | joint 0/6, larger 3/6, eye 1/12, ratio 2/12, rows 21/48 | P1, P2, P3, P4, P5, P6 |
| gemini-4-neon | initial | 27750 † | 0 | joint 2/6, larger 3/6, eye 6/12, ratio 8/12, rows 39/48 | P1, P2, P4, P5 |
| MiniMax-M4 | initial | 15262 | 0 | joint 0/6, larger 3/6, eye 0/12, ratio 2/12, rows 15/48 | P1, P2, P3, P4, P5, P6 |
| claude-opus-5-6 | initial | 22499 | 0 | joint 0/6, larger 3/6, eye 1/12, ratio 5/12, rows 20/48 | P1, P2, P3, P4, P5, P6 |
| qwen4-max | initial | 13381 | 0 | joint 0/6, larger 2/6, eye 0/12, ratio 2/12, rows 22/48 | P1, P2, P3, P4, P5, P6 |
| gpt-5.6-sol | initial | 17742 | N/A | gateway quota | N/A |

The larger side can be correct despite errors in one of the four vertical extrema or in the signed ratio difference. Two original expert contour sets each pass all six pairs. Six simple intensity threshold baselines achieved at most one complete pair.
