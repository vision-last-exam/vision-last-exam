# Previous version 0.6.0 only

[Original task and verifier](https://github.com/cdb342/vision-last-exam/tree/52859f74d1dae5addb9d09effd9067e2d11429d0/tasks/geo-gravel-shapes-001) · [Original verification and High results](https://github.com/cdb342/vision-last-exam/blob/52859f74d1dae5addb9d09effd9067e2d11429d0/tasks/geo-gravel-shapes-001/authoring/verification.md) · [Initial xhigh report](https://github.com/cdb342/vision-last-exam/blob/52859f74d1dae5addb9d09effd9067e2d11429d0/tasks/geo-gravel-shapes-001/authoring/astra-xhigh/README.md)

The previous version required at least 15 locations and 12 complete poses, with a different cast set and ordering.

- GPT-6.3 Astra High, 0/3 passed. Ordered diagnostics were 11/11, 11/11, 14/14 locations/complete poses.
- GPT-6.3 Astra xhigh, 1/3 passed. Ordered diagnostics were 15/15, 14/14, 13/13 locations/complete poses. The first trial passed and both subsequent trials failed.

The high/ directory preserves the original High answer files. Each xhigh/ subdirectory contains one submitted answer, its metrics, run metadata, verifier report and reward. These saved answers were verified with the previous grader. For reproduction use the linked historical checkout. No previous score counts toward the present three trials.
