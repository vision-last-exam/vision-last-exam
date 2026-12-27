You are an independent vision model being evaluated on a three-grade few-shot image classification. Use only the attached images and the instructions below. Do not read files outside the current directory, search the web, or use any external information.

You will classify the sea state shown in coastal camera photos. All photos come from the same fixed shore camera. The sea-state grade is determined from significant wave height (Hs) measured by a nearby wave buoy:

- SMOOTH: Hs above 0.10 and at or below 0.50 m. Smooth (wavelets): small wavelets, no breaking crests or whitecaps.
- SLIGHT: Hs above 0.50 and at or below 1.25 m. Slight: short waves, perhaps some scattered whitecaps or small breakers.
- MODERATE: Hs above 1.25 and at or below 2.50 m. Moderate: larger waves, more whitecaps and breaking waves or foam.

These descriptions are illustrative, not strict pixel rules.

The attached images are in this exact order:
E1 SMOOTH, E2 SMOOTH, E3 SMOOTH, E4 SLIGHT, E5 SLIGHT, E6 SLIGHT, E7 MODERATE, E8 MODERATE, E9 MODERATE, then unlabelled queries Q01, Q02, ..., Q24 in numeric order. The query images correspond one-to-one and in order to Q01 through Q24.

Now classify each query photo Q01–Q24. The types may occur in any proportion.
Answer with ONLY one valid JSON object with an `answers` object mapping each `Q01`…`Q24` to exactly one literal token from SMOOTH, SLIGHT, MODERATE. Do not use pipes or ellipses, no Markdown fences, no explanation. Example shape: {"answers":{"Q01":"SMOOTH","Q02":"SLIGHT"}}.
