You will classify the sea state shown in 24 coastal camera photos. All photos come from the same fixed shore camera. Sea-state grades use nearby-buoy significant wave height Hs (metres): SMOOTH (WMO2): 0.10 < Hs ≤ 0.50; SLIGHT (WMO3): 0.50 < Hs ≤ 1.25; MODERATE (WMO4): 1.25 < Hs ≤ 2.50. Visual guides: SMOOTH — small wavelets, no breaking crests/whitecaps; SLIGHT — short waves, perhaps scattered whitecaps/small breakers; MODERATE — larger waves, more whitecaps and breaking waves/foam. These guides are illustrative, not strict pixel rules.

Labelled examples (3 per type):
- E01,E02,E03 → SMOOTH: /workspace/assets/E01.jpg,/workspace/assets/E02.jpg,/workspace/assets/E03.jpg
- E04,E05,E06 → SLIGHT: /workspace/assets/E04.jpg,/workspace/assets/E05.jpg,/workspace/assets/E06.jpg
- E07,E08,E09 → MODERATE: /workspace/assets/E07.jpg,/workspace/assets/E08.jpg,/workspace/assets/E09.jpg

Queries: Q01–Q24 correspond respectively to /workspace/assets/Q01.jpg through /workspace/assets/Q24.jpg.

Write /workspace/answer.json as exactly one JSON object of the form {"answers": {"Q01": "<LABEL>", "Q02": "<LABEL>", ..., "Q24": "<LABEL>"}} where each <LABEL> is one literal accepted label: SMOOTH, SLIGHT, or MODERATE. Use exact uppercase labels with no surrounding whitespace; do not put pipes, alternatives, or ellipses inside a value. The top-level object must contain only the key "answers"; "answers" must contain exactly the 24 keys Q01–Q24, with no missing or extra keys. Duplicate JSON keys anywhere make the answer invalid. Missing, invalid, or extra entries award reward 0.

Scoring is deterministic and binary: reward is 1 if and only if the JSON is valid and obeys all key and label rules above, and all 24 labels exactly match the ground truth. Otherwise reward is 0. No partial credit.
