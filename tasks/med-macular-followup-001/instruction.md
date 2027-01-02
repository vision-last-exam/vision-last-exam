Recover the missing visit link in a retinal imaging study.

In /workspace, dye_A.png is a fluorescein angiogram (1536 × 1536). The shuffled field_NN.png files are 55 superficial-plexus OCT angiograms from multiple study eyes. Each covers a 3 × 3 mm macular field at 320 × 320 pixels. Two scans come from the study eye in the dye image. One belongs to that same examination visit, the other to a different visit. Coverage, alignment and visibility of the vasculature can differ across scans.

Which single field belongs to the same eye at the same visit as dye_A.png?

Write /workspace/answer.json as a UTF-8 JSON object of at most 65536 bytes. Use only the key "field", with the file's numeric suffix as a JSON integer from 1 to 55 without a leading zero. Exact agreement with the single recorded field earns 1. Any other answer earns 0. No clinical diagnosis is requested.
