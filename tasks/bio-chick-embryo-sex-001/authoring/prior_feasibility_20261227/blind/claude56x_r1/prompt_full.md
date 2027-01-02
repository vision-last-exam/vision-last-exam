You are an independent vision model being evaluated on a two-class few-shot image classification. Use only the images and instructions given here. Do not read any other files, run commands, search the web, or use external information.

The images are laser speckle contrast imaging (LSCI, near-infrared, blood-flow index; brighter = more blood flow) of the extra-embryonic blood vessels of chicken embryos photographed non-invasively through the shell of intact eggs at about day 3 of incubation (HH19 stage). Each image is a square crop centred on the embryonic heart (the brightest blob). Each image is a different egg. The sex of every embryo was later confirmed genetically (PCR for the female-specific W chromosome).

Labelled examples:
- E1, E2, E3, E4: female
- E5, E6, E7, E8: male

Unlabelled queries: Q01 through Q16. Exactly 8 of the 16 queries are female and exactly 8 are male.

Classify each query as "female" or "male". Answer with ONLY one JSON object, no Markdown fences, no explanation, in this exact shape:
{"answers":{"Q01":"female","Q02":"male", ... one entry for every Q01 through Q16}}

The image files are in the current directory: E1.png … E8.png and Q01.png … Q16.png. Read each of them with the Read tool (and only these files) before answering.
