# Frontier self-evaluation

| Model | Time | Valid JSON | Upper limbs | Lower limbs | Correct sites | Reward |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| GPT-6.1 Sol high | 68 min 56 s | Yes | 1/6 | 6/6 | 7/12 | 0 |
| GPT-6.3 Astra high | 6 min 55 s | Yes | 6/6 | 6/6 | 12/12 | 1 |

## Protocol

Each model completed one trial in a fresh Codex context with online inference. A local bridge to Harbor 0.31.0 provided code execution and image inspection in separate airgapped workspaces. Each had four CPUs, 3 GiB, 7,200 seconds, no default route or host mounts and `web_search = 0`. Both received the same instruction and only `front.mp4`, `side.mp4` and `motion.csv`. Neither received hints, prior work or grading feedback. We independently regraded both submissions. The site counts above are diagnostic. The grader awards one point only for the complete wiring map.

The oracle scored 1, nop scored 0 and all nine verifier probes passed in each environment. We excluded an earlier Sol attempt stopped by the operator before submission. The completed Sol trial started from scratch.

## Sol

Sol tracked the bar and limbs in both views, compared optical flow with the sensor traces and followed the feet backward through five recoveries. It identified both legs and the left upper arm. Its final candidate groups excluded the correct left forearm and right upper arm assignments. The resulting three-way error involved both forearms and the right upper arm. It also exchanged the hands. Ignoring side, it identified 10/12 segment types.

Sol's estimated time shifts were within 20 ms of the reference fit for every logger. In a post-trial check we held each logger at Sol's estimated shift, kept the reference visual measurements and solved the assignment again. All twelve sites were correct. This suggests that timing alone cannot explain the errors. Both sets of shifts are estimates.

## Astra

Astra tracked both ends of the bar in the front view and compared their accelerations. Taking the difference reduced the common motion of the lift and helped distinguish the two arms. It used the order in which the feet returned from the split to identify the two sides of the lower body. Correlations between neighboring sensors and the disclosed leg calibration helped place the remaining segments.

Astra flagged the upper arm and forearm as the hardest pair to distinguish at submission. It placed all six upper-limb sensors correctly, accounting for the entire five-site difference between the trials. Both solvers recovered every lower-limb site. These runs illustrate two approaches on one recording and provide no estimate of either model's repeat success rate.
