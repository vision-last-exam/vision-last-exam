# Offline §2.2 Frontier Evaluation Log (`gpt-6.3-astra`, `xhigh`)

- **Task ID:** `forensics-ink-crossing-001`
- **Harness:** `harbor==0.31.0` (`--agent codex --env docker --model openai/gpt-6.3-astra --effort xhigh --ak disable_web_search=true`, strictly offline, `0` outbound network calls, `0` API/HTTP errors)
- **Result:** **`reward = 0`**
- **Compute:** `93` ATIF steps · `49m 8s` wall time · `5,669,706` total tokens (`8,182` reasoning tokens)

## Failure Attribution

Decoded `10 / 10` ordered chemical instrument pairs and `10 / 10` surface deposition orders (`upper_instrument`, `0` layer-attribution errors), isolating the failure to pure junction localization drift on `case_03` (`[136.5, 127.5]` vs. reference `[146.00, 143.48]`, Euclidean error `18.59 px > 18.0 px`; the agent's own step-89 check noted `12.4 px` offset from its extrapolated arm-centerline intersection).

## Verifier Report (`verifier/report.json`)

```json
{
  "reward": 0,
  "total": 10,
  "junctions": 9,
  "ordered_pairs": 10,
  "upper_tools": 10
}
```

## Graded Submission (`answer.json`)

```json
{
  "case_01": {
    "instruments": [
      "tool_3",
      "tool_7"
    ],
    "junction_xy": [
      100.5,
      115.5
    ],
    "upper_instrument": "tool_7"
  },
  "case_02": {
    "instruments": [
      "tool_8",
      "tool_1"
    ],
    "junction_xy": [
      161.5,
      144.5
    ],
    "upper_instrument": "tool_1"
  },
  "case_03": {
    "instruments": [
      "tool_3",
      "tool_6"
    ],
    "junction_xy": [
      136.5,
      127.5
    ],
    "upper_instrument": "tool_6"
  },
  "case_04": {
    "instruments": [
      "tool_2",
      "tool_5"
    ],
    "junction_xy": [
      146.5,
      120.5
    ],
    "upper_instrument": "tool_2"
  },
  "case_05": {
    "instruments": [
      "tool_7",
      "tool_3"
    ],
    "junction_xy": [
      139.5,
      100.5
    ],
    "upper_instrument": "tool_7"
  },
  "case_06": {
    "instruments": [
      "tool_6",
      "tool_4"
    ],
    "junction_xy": [
      123.5,
      134.5
    ],
    "upper_instrument": "tool_4"
  },
  "case_07": {
    "instruments": [
      "tool_3",
      "tool_6"
    ],
    "junction_xy": [
      112.5,
      129.5
    ],
    "upper_instrument": "tool_3"
  },
  "case_08": {
    "instruments": [
      "tool_2",
      "tool_5"
    ],
    "junction_xy": [
      136.5,
      146.5
    ],
    "upper_instrument": "tool_5"
  },
  "case_09": {
    "instruments": [
      "tool_1",
      "tool_8"
    ],
    "junction_xy": [
      110.5,
      93.5
    ],
    "upper_instrument": "tool_1"
  },
  "case_10": {
    "instruments": [
      "tool_7",
      "tool_4"
    ],
    "junction_xy": [
      127.5,
      131.5
    ],
    "upper_instrument": "tool_7"
  }
}
```
