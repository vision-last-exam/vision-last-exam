# Local frontier self-evaluation for the first submission

**Reward 1.0, 22 of 22 queries correct.** The trial took 24 minutes 36 seconds, including setup and grading, and logged 87 tool calls. It finished without errors or retries. Regrading the submitted file confirmed all 22 focal identities, 66 rings, 392 triples and the start frames for all 303 participating cells. The contestant flagged uncertainty about Q02, Q09 and Q10 after submitting. All three were correct.

## Test conditions

One fresh **GPT-6.3 Astra xhigh** Codex subagent received the exact English prompt and access to an isolated Linux workspace. It had no previous conversation, data-source information, hints, grading feedback, access to the answer key or web search (`web_search = 0`). The initial workspace contained only 32 PNGs and `probes.json` (19,768,794 bytes). There was a single final submission.

The evaluation used Harbor 0.31.0 and Docker, 4 CPUs, 4 GiB, 10 GiB specified storage and a 7,200-second agent timeout. The outer guest had no Internet route. The Docker network was internal and the runtime had no bind mounts. The task declares public networking as required. During the local build an offline wheelhouse supplied the exact dependency versions in the task Dockerfile. The oracle earned 1 and the no-op agent earned 0. Both public-input reconstructions also earned 1.

The model used the built-in Codex service. An adapter relayed its shell and image-view requests to the Harbor container. No separate API client was used. The isolation applies to the contestant’s tools. Inference ran online through Codex. This was a local self-evaluation. The maintainers’ tool interface, scheduling and image build can differ.

## Design history

Six development prototypes were solved in separate fresh trials. The initial quartet reconstruction used ultra effort. The xhigh trials solved full junction rings with a dense index, sparse dated points, undated absolute positions, anonymous points with signed displacements, then anonymous points with 15 squared step lengths per cell. Those measurements each belonged to a single trajectory. In the submitted task, identifying either cell and dating the fragment both depend on finding its partner. The original imagery and the 22 regions have stayed fixed. None of the earlier results is a trial on these inputs.
