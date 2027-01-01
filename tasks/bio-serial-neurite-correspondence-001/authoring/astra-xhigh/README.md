# Offline failure analysis

**GPT-6.3 Astra, xhigh · reward 0**

At P070 the agent traced the correct starting profile but followed a neighboring process to the final section.

## What went wrong

In the southeast field the point at (371, 246) has expert endpoints [22990, 31283]. The submitted pair was [22990, 34959]. Both proposed labels exist in the corresponding endpoint maps. The verifier identifies P070 as the only incorrect pair.

The narrow middle profile expands sharply in one direction. In sections 09 and 10 it covers 201 and 186 pixels. At section 11 it extends from y = 157 through 242 and covers 1,168 pixels. The neighboring profile runs alongside it. Following the smaller silhouette can therefore change the identity being traced.

The annotated section 10 mask shares 116 pixels with the section 11 profile leading to 31283 and none with the one leading to 34959. In the last step the section 17 mask overlaps the correct endpoint by 3,115 pixels and the submitted endpoint by zero. Use the [source audit](../README.md) to inspect P070 with and without outlines. The endpoint maps and intervening micrographs are the only image inputs to the agent.

## Reproduction

Codex CLI 0.180.0-alpha.5.1 ran in an isolated Windows workspace with the task's pinned dependencies. The host provided model inference. Workspace TCP probes to two external addresses were denied with error 10013, web search was disabled and the trajectory contains no web searches. Both the agent and the verifier exited normally. A fresh offline replay reproduced the report.

The [run manifest](failure/run.json) includes settings and file hashes. The [trajectory](failure/trajectory.jsonl) retains agent messages and completed tool events with local paths normalized and command outputs represented by hashes and lengths. The [answer](failure/answer.json) and [report](failure/report.json) use LF line endings.

## Replay from the task directory

```bash
python tests/evaluate.py --gt tests/gt.json --pred authoring/astra-xhigh/failure/answer.json --reward /tmp/vle-reward.txt --report /tmp/vle-report.json
diff -u authoring/astra-xhigh/failure/report.json /tmp/vle-report.json
cat /tmp/vle-reward.txt
```
