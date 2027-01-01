Watch /workspace/A.mp4 and /workspace/B.mp4. Each silent clip shows the first 10 seconds of a different composition by Frédéric Chopin mimed on an unmarked surface. Identify each work from the visible performance.

Use the same shuffled list in /workspace/candidates.txt for both clips. Each line contains an integer ID followed by a tab and a work description. Use the ID at the start of the line, not the opus or catalogue number. Each work may be used at most once. Use only the supplied files and local analysis tools. No internet access, external recordings or scores.

Write /workspace/answer.json as a single JSON object with exactly two keys, "A" and "B". Each value must be a different integer between 1 and 255 inclusive. Both IDs must match for reward 1. Otherwise the reward is 0.
