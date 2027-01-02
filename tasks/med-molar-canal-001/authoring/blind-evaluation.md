# Blind pilot evaluation

Development experiment, 30 December 2026. Each solver received only the task statement, asset names and isolated access to the images. The Python process was offline (web_search = 0) with NumPy, SciPy, Pillow and OpenCV. The inference service received the prompt and any requested views. No references, feedback, repository access or inter-model exchange were provided. High effort requested where supported. These local trials used a custom Python loop, not the official leaderboard harness. Harbor oracle and nop were tested separately.

Each initial trial had up to eight replies, a nominal 26,000 generated tokens and up to four images per step, resized to at most 1,440 px on the long side. An independent retry after an unsuccessful delivery allowed ten replies and 36,000 tokens. Failures to deliver are reported separately. A dagger indicates provider usage above the nominal limit. The early Gemini dental run did not track completion_tokens correctly during execution. Totals are recomputed from provider receipts. DeepSeek returned a generic DeepSeek-Flash identifier. No particular leaderboard snapshot is inferred. The gateway lacked both exact leaderboard DeepSeek routes. Kimi reported a quota limit. Non-deliveries are excluded from accuracy.

| Requested route | Attempt | Output tokens | Reward | Components | Missed pairs |
|---|---|---:|---:|---|---|
| gpt-6.3-astra | initial | 25114 | 0 | inventory 6/6, pairs 6/17, gap 8/17 | AR-46, AR-47, AL-36, AL-37, BR-46, BL-36, BL-37, CR-46, CR-47, CR-48, CL-36 |
| gpt-6.1-sol | initial | 24617 | 0 | inventory 6/6, pairs 4/17, gap 10/17 | AR-46, AR-47, AL-36, AL-37, BR-46, BR-47, BL-36, BL-37, BL-38, CR-46, CR-47, CL-36, CL-37 |
| deepseek-v4.1-flash-1214 | initial | 15577 | 0 | inventory 5/6, pairs 0/17, gap 2/17 | AR-46, AR-47, AR-48, AL-36, AL-37, AL-38, BR-46, BR-47, BR-48, BL-36, BL-37, BL-38, CR-46, CR-47, CR-48, CL-36, CL-37 |
| gemini-4-neon | initial | 41698 † | 0 | inventory 6/6, pairs 1/17, gap 4/17 | AR-46, AR-47, AR-48, AL-36, AL-37, AL-38, BR-46, BR-47, BR-48, BL-36, BL-37, BL-38, CR-46, CR-47, CL-36, CL-37 |
| MiniMax-M4 | initial | 18782 | N/A | empty_response | N/A |
| MiniMax-M4 | retry | 35797 | N/A | empty_response | N/A |
| claude-opus-5-6 | initial | 25731 | 0 | inventory 5/6, pairs 0/17, gap 4/17 | AR-46, AR-47, AR-48, AL-36, AL-37, AL-38, BR-46, BR-47, BR-48, BL-36, BL-37, BL-38, CR-46, CR-47, CR-48, CL-36, CL-37 |
| qwen4-max | initial | 22524 | 0 | inventory 5/6, pairs 0/17, gap 3/17 | AR-46, AR-47, AR-48, AL-36, AL-37, AL-38, BR-46, BR-47, BR-48, BL-36, BL-37, BL-38, CR-46, CR-47, CR-48, CL-36, CL-37 |
| gpt-5.6-sol | initial | 8961 | 0 | inventory 5/6, pairs 0/17, gap 1/17 | AR-46, AR-47, AR-48, AL-36, AL-37, AL-38, BR-46, BR-47, BR-48, BL-36, BL-37, BL-38, CR-46, CR-47, CR-48, CL-36, CL-37 |

Inventory counts exact tooth sets for each stack. The gap column tests separation only. The pairs column requires both endpoints and separation. A correct inventory alone was insufficient. The GPT-6.3 run identified all six sets yet missed eleven of seventeen joint targets.

## Sensitivity of endpoint localization

Post hoc analysis only. The judge always used 5 voxels for each endpoint and 4 for separation. The near-minimum band and common-pair requirement are unchanged in all columns. Independent blinded dental reader calibration remains outstanding.

| Route | Attempt | 5 / 4 | 7 / 6 | 10 / 8 |
|---|---|---:|---:|---:|
| claude-opus-5-6 | v1 | 0/17 | 0/17 | 0/17 |
| deepseek-v4.1-flash-1214 | v1 | 0/17 | 0/17 | 1/17 |
| gemini-4-neon | v1 | 1/17 | 3/17 | 5/17 |
| gpt-5.6-sol | v1 | 0/17 | 0/17 | 0/17 |
| gpt-6.1-sol | v1 | 4/17 | 5/17 | 6/17 |
| gpt-6.3-astra | v1 | 6/17 | 13/17 | 15/17 |
| qwen4-max | v1 | 0/17 | 0/17 | 1/17 |
