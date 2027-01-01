# Blind coding trials

| Effort | Python rounds | Images | Wall s | Signed positions | Final cards | Exact takes | Reward |
|---|---:|---:|---:|---:|---:|---:|---:|
| high | 32 | 55 | 1920 | 152/152 | 27/32 | 6/8 | 0 |
| xhigh | 32 | 58 | 3136 | 152/152 | 30/32 | 7/8 | 0 |

- **high**. C card slots 1, 2. E card slots 2, 3, 4.
- **xhigh**. C card slots 2, 4.

OpenLux returned the model identifier `gpt-6.3-astra`. We requested high and xhigh separately. The serving stack and actual reasoning effort cannot be verified independently. Each fresh conversation received the task text, filenames and the same Python execution interface. No worked example, solution, metadata from the authors, labels or grading signal was supplied.

Each agent had up to 32 Python executions and 7,200 wall seconds, including API calls. Network access was disabled inside the execution namespace (`web_search = 0`). A controller outside it relayed code results and up to two requested images per round. The Python process had one CPU and 4 GiB RAM with NumPy, SciPy, OpenCV, Pillow and PyAV. This is an API coding harness with limited previews, distinct from the Harbor oracle/nop tests. The controller checked media hashes at the boundaries. Both trials returned final JSON. The last xhigh request was retried after a transport timeout. Its completed answer was scored. The timeout did not determine either reward. Run `python authoring/replay.py` in the task directory to verify hashes and reproduce the reports without API access.

## Separate visual solve

A fresh Codex agent was instructed to access only the task description and eight videos for evidence. It inspected the pixels using its own code, with no grading feedback or shared conversation history. It recovered 152/152 signed positions and 32/32 identities, reward 1. See its [visual observations](independent/observations.md) and frozen submission. This was a file-access instruction on a shared host and used a different tool budget from the API trials. It supports solvability and limits claims about difficulty.

One attempt per setting describes the observed outcomes. It is insufficient to infer a population pass rate. Two earlier versions used the same eight source takes with chronological footage. Xhigh solved both. These are development results on a reused set of takes. No transfer to new scenes or robustness across repeated attempts is claimed.
