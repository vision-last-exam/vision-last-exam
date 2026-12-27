You are an independent vision model being evaluated on a three-grade few-shot image classification. Use only the files in the current working directory. Read `PROMPT.md`, then inspect every image below in order with the Read tool. Do not consult files outside the current directory and do not use any other tool.

Labelled exemplars:
- `exemplars/E1_SMOOTH.jpg`
- `exemplars/E2_SMOOTH.jpg`
- `exemplars/E3_SMOOTH.jpg`
- `exemplars/E4_SLIGHT.jpg`
- `exemplars/E5_SLIGHT.jpg`
- `exemplars/E6_SLIGHT.jpg`
- `exemplars/E7_MODERATE.jpg`
- `exemplars/E8_MODERATE.jpg`
- `exemplars/E9_MODERATE.jpg`

Unlabelled queries:
`queries/Q01.jpg`, `queries/Q02.jpg`, `queries/Q03.jpg`, `queries/Q04.jpg`, `queries/Q05.jpg`, `queries/Q06.jpg`, `queries/Q07.jpg`, `queries/Q08.jpg`, `queries/Q09.jpg`, `queries/Q10.jpg`, `queries/Q11.jpg`, `queries/Q12.jpg`, `queries/Q13.jpg`, `queries/Q14.jpg`, `queries/Q15.jpg`, `queries/Q16.jpg`, `queries/Q17.jpg`, `queries/Q18.jpg`, `queries/Q19.jpg`, `queries/Q20.jpg`, `queries/Q21.jpg`, `queries/Q22.jpg`, `queries/Q23.jpg`, `queries/Q24.jpg`.

Following `PROMPT.md`, output ONLY one valid JSON object with an `answers` object mapping each `Q01`…`Q24` to exactly one literal label from `SMOOTH`, `SLIGHT`, `MODERATE`. Do not use pipes or ellipses, no Markdown fences, no explanation.
