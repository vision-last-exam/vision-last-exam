# Frontier self-evaluation

GPT-6.3 Astra High passed **0/3** fresh blind attempts on version 0.20.0. Each run used an independent context, the public instruction and a fresh workspace copy. Local Python and compiled code were allowed. Network access, web search, external data, other runs and scoring feedback were prohibited by instruction (`web_search = 0`). The local host had no OS-level network isolation. Each run had 1,500 seconds of host uptime, excluding system sleep. A separate process kept the last observed answer within budget. The included verifier scored these files and the scores were replayed. These are three observations on one instance outside Harbor.

The input digest is `8ee507dde30509a344e911921a96bf8601ec460bfa752b8669f36c79c6ea9a8e`. Hash the instruction first and then the workspace files by ascending filename. For each file feed the relative UTF-8 name, one zero byte and the raw 32-byte SHA-256 digest into a running SHA-256. Names begin with `workspace/` except `instruction.md`. See [the machine-readable results](self_eval_details.json).

| Run | Last file (s) | Correct signs | Exact courses | Reward |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1456.2 | 2,783/5,504 | 0/172 | 0 |
| 2 | 1459.0 | 2,808/5,504 | 0/172 | 0 |
| 3 | 1406.7 | 2,721/5,504 | 0/172 | 0 |

The single scored object is the complete primary program. Sign and course counts are diagnostic only. The JSON record reports the number of correct signs in each course in order 0 through 171. A missing or invalid record earns no credited signs. A guessed binary sign has a 50% chance of agreement under a uniform independent prior.

## What happened

1. The solver reported assembling all 27 sections and tracking the tow paths across both faces. The distributor and switch inversion remained incomplete. It substituted positive switch signs and returned its estimated effective commands.
2. The solver reported recovering the tow paths and fitting the detector phases. Its approximate calibration and switch estimates agreed on only 5,446 of 8,396 inferred optical readings by its own diagnostic. The resulting primary program had errors across the cycle.
3. The solver reported tracking the weave, fitting aperture phases and recovering mirror wiring. Its diagnostic retained 31 inconsistent readings. It did not resolve the switch words and submitted its effective-command estimate as the primary program.

The image-only reference scores 1, including on an alternate specimen generated with changed actuator settings. Constant programs score 0. The finite [optical check](POLARITY.md) and the noisy textile reconstruction are evaluated separately in the [author notes](README.md).
