# Blind evaluation

One local GPT-6.3 Astra xhigh trial ran in Harbor 0.31.0. The solver could inspect the task images and execute code, with web search disabled and no external network in the solver container. It had no access to the key, verifier, authoring files or oracle. Testing stopped after the first failure. The reference, answer and output report can be compared field by field.

The tested instruction ends at the image credit. The submission adds the final paragraph specifying the existing file-size and JSON checks. To reconstruct the tested instruction, remove that last paragraph and its preceding blank line, retaining one trailing LF after the credit. The SHA-256 of the tested instruction is in `run.json`. The media, queries, answer key and grading code are unchanged. These evaluation records were added after testing.

From the task directory, replay the answer with Python 3.11 in an empty output directory.

```sh
python3 tests/evaluate.py authoring/astra-xhigh/answer.json /tmp/vle-replay
```

The resulting report should agree with `authoring/astra-xhigh/report.json`. The oracle simply replays the reference. No human baseline was measured.
