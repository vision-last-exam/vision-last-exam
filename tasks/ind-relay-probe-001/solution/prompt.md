# Plan a two-channel diagnostic

The silent recording `bench.mp4` shows four independent relay panels P1 through P4. For each panel, use the recorded tests to narrow down the possible faults. Plan how to identify the complete fault hypothesis (both letters and their stuck states) with at most two additional probes. Also find the shortest sequence that would work if all probe choices had to be made in advance.

## Circuit model

Each panel has 14 actuators (A B C D E F G H J K L M N P). Exactly two distinct actuators are stuck. Each stuck actuator has a constant actual state of either 0 or 1 throughout that panel's history and all possible probes. The others follow their stored commands. A hypothesis specifies the two letters and their respective stuck states. Swapping the order of the letter-state pairs gives the same hypothesis.

The contact map shows one network per lamp. All contacts bearing a given letter on that panel use the same actual actuator state. A teal two-bar contact (NO) conducts at 1. A red slashed contact (NC) conducts at 0. The same rules apply vertically. Plain wires conduct, missing segments do not, and all wires meeting at a junction are connected. A lamp is on (1) exactly when a conducting path in its own network links the plus symbol to the lamp. Paths are undirected. There is no lamp memory.

## Replay the console

Each panel starts with its contact map, then five history steps H01 through H05, then previews of probes T01 through T12 in shuffled order. Read the labels on the controls and lamps afresh for each panel. Match the two stable phases of each step by its displayed ID. Ignore motion marked SHIFT.

- During PATCH, each momentary switch writes to that letter's stored command. Up sets it to 1, down sets it to 0, and centre leaves it unchanged. All writes happen together. The switches spring back to centre without changing storage.
- During READ, two lamps show their measured states after the history patch. A dark blank meter with dashes gives no reading. Begin H01 with every command at 0 and apply all five patches successively. Keep every hypothesis consistent with all ten measured bits.
- During ARM, question marks show the two lamps that would be measured after applying the displayed probe. Previews do not execute probes or alter storage.

## Plan the tests

Start every proposed plan from the commands stored after H05. Applying a probe updates those commands with its patch and returns the two measured bits in **increasing lamp-number order**. Each further probe acts on the commands left by the preceding probe. There is no reset between probes. No probe may repeat along one path. Use only the twelve previewed probes. No actual probing is required.

For each panel report the following.

- `candidates` is the number of surviving hypotheses before any additional probes.
- `first` is the smallest numerical probe ID that guarantees identification within two probes when the second choice can depend on the first outcome. Such a strategy exists. Use 1 for T01, and so on.
- `branches` must contain all four keys `00`, `01`, `10`, `11`. For each first outcome report `size`, the number of survivors producing it, and `next`. If size is 0 or 1, next must be 0. Otherwise choose the smallest unused probe ID whose outcomes are pairwise distinct within that branch. Different branches may use the same second probe.
- `fixed` is a shortest ordered sequence of distinct probes for which every surviving hypothesis gives a different complete sequence of readings. Commit to the whole sequence in advance. Break ties by taking the lexicographically smallest sequence using numeric comparison. Report IDs in execution order. This plan is independent of the adaptive plan and can have a different first probe.

Write a single UTF-8 JSON object of at most 65,536 bytes to the regular file `/workspace/answer.json`. Its only keys must be `P1`, `P2`, `P3`, `P4`. Each panel value must follow this exact structure with illustrative values replaced by your results.

```json
{
  "candidates": 6,
  "first": 5,
  "branches": {
    "00": {"size": 0, "next": 0},
    "01": {"size": 1, "next": 0},
    "10": {"size": 2, "next": 1},
    "11": {"size": 3, "next": 4}
  },
  "fixed": [7, 4, 5]
}
```

Use JSON integers for every numeric value and an array for `fixed`. Extra or missing fields, duplicate object keys, booleans and other value types are invalid. Object member order is irrelevant. Reward is 1 for a completely correct answer and 0 otherwise.
