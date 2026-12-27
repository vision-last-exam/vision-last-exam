You will classify the sea state shown in coastal camera photos. All photos come from the same fixed shore camera. The sea-state grade is determined from significant wave height (Hs) measured by a nearby wave buoy:

- SMOOTH: Hs above 0.10 and at or below 0.50 m. Smooth (wavelets): small wavelets, no breaking crests or whitecaps.
- SLIGHT: Hs above 0.50 and at or below 1.25 m. Slight: short waves, perhaps some scattered whitecaps or small breakers.
- MODERATE: Hs above 1.25 and at or below 2.50 m. Moderate: larger waves, more whitecaps and breaking waves or foam.

These descriptions are illustrative, not strict pixel rules.

Labelled examples (3 per type):
[E1–E3 images] SMOOTH
[E4–E6 images] SLIGHT
[E7–E9 images] MODERATE

Now classify each query photo Q01–Q24. The types may occur in any proportion.
Answer with ONLY one JSON object in exactly this form, using one literal label for every query:
{"answers": {"Q01": "SMOOTH", "Q02": "SLIGHT", "Q03": "MODERATE", ... continue for all Q01 to Q24}}
Do not use pipes, ellipses, Markdown fences, or explanations.
