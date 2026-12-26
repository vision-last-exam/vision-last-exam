# Identify the concealed transmission

The 49 simulated inspection frames /workspace/assets/frame00.png through frame48.png show four input shafts above four output shafts. Number each row from 1 to 4 left to right. Each orange index is fixed to its wheel. Dark static guards obscure some indices. The drive train is inside the housing. The visible wheels are indicators and their apparent teeth do not determine the internal ratios.

The four operating intervals span frames 00–12, 12–24, 24–36 and 36–48, including both endpoints. Within each interval each output follows exactly one distinct input. For every step, output angular displacement equals its input displacement times a constant signed ratio. Positive means the same direction. Each interval uses each of -1.5, -0.75, 0.5 and 1.25 once. No shaft moves 110 degrees or more per step. At switching frames positions stay continuous but the next step uses the new routing.

Return four arrays in interval order, each containing four pairs in output order. Each pair is [input_number, signed_ratio] with an integer input number. Both entries must be exact.

Write only the requested JSON array to /workspace/answer.json in UTF-8, at most 65536 bytes. All dimensions and ordering are mandatory. Values must be finite JSON numbers, never strings or booleans. Missing, malformed or extra data fail. The reward is 1 only if every entry passes, otherwise 0.
