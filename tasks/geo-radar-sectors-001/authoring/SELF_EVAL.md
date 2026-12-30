# Blind agent trials

Each completed agent got the public instructions and assets only, in a fresh local Codex CLI work directory standing in for /workspace. Web search and network access from executed code were disabled. Hosted inference used the CLI's own service connection. Python 3.12, NumPy 2.2.6, OpenCV 4.11 and Pillow 11.2 were available. The limit was 90 minutes per run. No previous attempts, ground truth or hints were supplied. Inputs were checked after the run. The accompanying JSON records requested model IDs, dates, output hashes, diagnostic counts and loader issues. These descriptive trial counts do not estimate a population pass rate.

- gpt-6.3-astra / High (u1). Reward 1. flight correct, 220/220 positions, 55/55 full sweeps, by volume 44/44/44/44/44.
- gpt-6.1-sol / High (u2). Reward 1. flight correct, 220/220 positions, 55/55 full sweeps, by volume 44/44/44/44/44.
- gpt-5.6-luna / High (u3). Reward 0. flight correct, 16/220 positions, 4/55 full sweeps, by volume 4/4/0/8/0.
  - Incorrect sweep cells (1-based volume.tilt): 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.8, 1.9, 1.10, 1.11, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.8, 2.9, 2.10, 2.11, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10, 3.11, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9, 4.10, 4.11, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9, 5.10, 5.11.

Luna preserved the correct cycle and direction of all 55 scans and found the correct launch. Twenty-one sweeps retained the actual start quadrant irrespective of time and tilt. Four of 55 complete sweep placements matched. Checking the predicted ordering against source header angles yields 36/50 within-volume advance errors outside the published ranges and 38/44 between-volume errors. This is a joint orientation and volume assignment failure rather than a malformed or absent answer.

On macOS, the initial SciPy 1.15.3 build raised a native loader error on some optimization imports for gpt-6.3-astra, gpt-6.1-sol. A successful answer remains a success. A failed run with that limitation is not used as clean evidence of difficulty.
