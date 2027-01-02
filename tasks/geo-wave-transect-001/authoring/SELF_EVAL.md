# Independent blind evaluation

Each requested configuration had one fresh ephemeral Codex CLI run at high effort with local code execution, an image viewer and a 90-minute limit. Only the instruction, public assets and generic workspace instructions were supplied. Web search was disabled (web_search=0), shell networking was denied and access outside the workspace was restricted. Model inference used the Codex service. No correctness feedback, previous session, source archives or oracle was provided. The runtime used SciPy 1.17.1, while the separate Docker oracle uses 1.15.3. Reported wall times include service latency.

| Configuration | Time | Reward | Checks |
|---|---:|---:|---|
| gpt-6.3-astra | 460 s | 0 | 17/17 stations, MAE fast/slow 0.08825/0.06869, RMS 0.09841/0.08293 m/s |
| gpt-6.1-sol | 694 s | 0 | 17/17 stations, MAE fast/slow 0.11444/0.06867, RMS 0.14846/0.10463 m/s |

Astra recovered the station groupings and the slow profile. Its fast profile passed the RMS test but exceeded the MAE cutoff by 0.00825 m/s. A change of the latter threshold to 0.09 would reverse its overall result. This is an after-the-fact sensitivity statement only. The threshold was fixed before testing and has not been changed. Sol used correlated motion, tracer tracking and a gravity-wave model. It passed all 17 assignments and the slow profile, but the fast errors were 0.11444 MAE and 0.14846 RMS. At fast station 17 it underestimated the archive by about 0.456 m/s. Even after excluding its single worst fast station for diagnosis only, the other 16 give MAE 0.09307 m/s. For Astra the corresponding diagnostic is 0.08285 m/s. Omitting both end stations would bring Astra's fast MAE below 0.08, while Sol's would still exceed it. These after-the-fact calculations do not affect either score. Both models are capable of the grouping and significant elements of the physical inversion. The data do not show that membership was the reason for failure.

A visible cable helps group one survey. The field estimate has substantial spread and the fast MAE is sensitive to window placement. Two later consecutive windows miss the MAE threshold. Astra missed the fast MAE limit by 0.00825 m/s. Sol underestimated fast station 17 by about 0.456 m/s and would still miss the MAE limit after removing its worst point. Full per-station residuals and sensitivity analysis are included. These are single attempts within one model family. No population success rate is inferred. Input hashes, answer hashes and verifier outputs are in self_eval.json.

### Astra station-level audit

Wrong survey choices []. Each numeric column is prediction minus the archived field estimate in m/s. The thresholds apply to whole profiles.

| Station | Fast error | Slow error |
|---|---:|---:|
| 1 | -0.1748 | -0.0400 |
| 2 | 0.0976 | 0.0000 |
| 3 | 0.1148 | 0.0425 |
| 4 | 0.1163 | 0.0500 |
| 5 | 0.1285 | 0.0700 |
| 6 | 0.1253 | 0.0578 |
| 7 | 0.0946 | 0.0590 |
| 8 | 0.0750 | 0.0627 |
| 9 | 0.1003 | 0.0630 |
| 10 | 0.0837 | 0.0660 |
| 11 | 0.0313 | 0.0705 |
| 12 | 0.0498 | 0.0506 |
| 13 | 0.0560 | 0.0616 |
| 14 | 0.0282 | -0.0189 |
| 15 | 0.0136 | -0.0910 |
| 16 | 0.0592 | -0.1625 |
| 17 | -0.1514 | -0.2017 |

### Sol station-level audit

Wrong survey choices []. Each numeric column is prediction minus the archived field estimate in m/s. The thresholds apply to whole profiles.

| Station | Fast error | Slow error |
|---|---:|---:|
| 1 | -0.1998 | -0.0700 |
| 2 | 0.1226 | -0.0350 |
| 3 | 0.0948 | 0.0325 |
| 4 | 0.1063 | 0.0100 |
| 5 | 0.1285 | 0.0400 |
| 6 | 0.1153 | 0.0228 |
| 7 | 0.0796 | 0.0440 |
| 8 | 0.0400 | 0.0027 |
| 9 | 0.1253 | 0.0380 |
| 10 | 0.0887 | 0.0060 |
| 11 | -0.0187 | -0.0145 |
| 12 | 0.0498 | -0.0444 |
| 13 | 0.0810 | -0.0134 |
| 14 | 0.0482 | -0.0989 |
| 15 | -0.0964 | -0.2310 |
| 16 | 0.0942 | -0.2375 |
| 17 | -0.4564 | -0.2267 |
