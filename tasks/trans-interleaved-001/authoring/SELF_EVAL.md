# Blind agent trials

Each completed agent got the public instructions and assets only, in a fresh local Codex CLI work directory standing in for /workspace. Web search and network access from executed code were disabled. Hosted inference used the CLI's own service connection. Python 3.12, NumPy 2.2.6, OpenCV 4.11 and Pillow 11.2 were available. The limit was 90 minutes per run. No previous attempts, ground truth or hints were supplied. Inputs were checked after the run. The accompanying JSON records requested model IDs, dates, output hashes, diagnostic counts and loader issues. These descriptive trial counts do not estimate a population pass rate.

- gpt-6.3-astra / High (x1). Reward 1. 40/40 placements, 20/20 rows, 20/20 gaps, 40/40 offsets.
- gpt-6.1-sol / High (x2). Reward 1. 40/40 placements, 20/20 rows, 20/20 gaps, 40/40 offsets.
- gpt-5.6-luna / High (x3). Reward 0. 0/40 placements, 0/20 rows, 9/20 gaps, 40/40 offsets.
  - Incorrect offset packet IDs: none.
  - Incorrect slot indices (zero-based): 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19.

The Luna answer keeps the correct pairs and 17/19 directed adjacencies but permutes three blocks. See authoring/README.md for the head-to-head seam test.

On macOS, the initial SciPy 1.15.3 build raised a native loader error on some optimization imports for gpt-6.3-astra, gpt-6.1-sol. A successful answer remains a success. A failed run with that limitation is not used as clean evidence of difficulty.
