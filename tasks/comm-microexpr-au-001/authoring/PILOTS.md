# Pilot record

The original Codex session metadata for both runs records **GPT-6.3 Astra** (`gpt-6.3-astra`, reasoning effort `high`, Codex 0.177.4). Model and effort were recovered from the original run records after the initial submission. No new predictions were generated for this update.

Each run used a fresh context with local code execution enabled. The agent was instructed to read only the assigned prompt and anonymous videos, work offline and return one JSON answer. It used Python and FFmpeg for frame inspection. No web search or remote retrieval appears in the recorded tool calls. Network and file restrictions were by instruction on a shared host, with no independent network enforcement. The local scorer replay is separate from model inference.

The final clips were chosen after exploratory runs. The packaged prompt adds the Harbor answer path. Replaying predictions below checks scoring only.

## Five-clip AU pilot, restricted to F–H

The full D–H run scored 4/5 (reward 0). D was correctly reported as AU1 + AU2 and E as AU4. Both are outside this task. The F–H result is a retrospective subset of that run.

| Clip | Reference | Prediction |
|---|---|---|
| F | ["AU12"] | ["AU12"] |
| G | ["AU12"] | ["AU12"] |
| H | ["AU1", "AU2"] | ["AU2"] |

Exact matches 2/3. Reward 0.

## Standalone three-clip pilot (submitted inputs)

| Clip | Reference | Prediction |
|---|---|---|
| F | ["AU12"] | ["AU12"] |
| G | ["AU12"] | ["AU12"] |
| H | ["AU1", "AU2"] | ["AU1", "AU2"] |

Exact matches 3/3. Reward 1.

The standalone run matched all three events. In the longer run the agent retained AU2 on H but omitted the inner brow raise (AU1). This discrepancy does not establish consistent failure on the submitted task.
