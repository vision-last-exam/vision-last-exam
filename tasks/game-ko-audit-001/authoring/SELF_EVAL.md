# Blind agent trials

Each completed agent got the public instructions and assets only, in a fresh local Codex CLI work directory standing in for /workspace. Web search and network access from executed code were disabled. Hosted inference used the CLI's own service connection. Python 3.12, NumPy 2.2.6, OpenCV 4.11 and Pillow 11.2 were available. The limit was 90 minutes per run. No previous attempts, ground truth or hints were supplied. Inputs were checked after the run. The accompanying JSON records requested model IDs, dates, output hashes, diagnostic counts and loader issues. These descriptive trial counts do not estimate a population pass rate.

- gpt-6.3-astra / High (g1). Reward 1. histories correct, matching correct, keys correct.
- gpt-6.1-sol / High (g2). Reward 1. histories correct, matching correct, keys correct.
- gpt-5.6-luna / High (g3). Reward 0. histories wrong, matching correct, keys correct.
  - Incorrect parts: histories.

Luna reproduced the terminal-board count and both minimal disclosure sets but returned 3,145,680 histories. The sensitivity study replays an intermediate misreading from the Luna trial. Its score is determined only by its final submitted file.
