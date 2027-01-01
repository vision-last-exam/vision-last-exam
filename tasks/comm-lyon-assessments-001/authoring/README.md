# Property assessments of Lyon

[Data Recognition for Medieval Accounting Records, version 1](https://zenodo.org/records/13757090) · [DOI 10.5281/zenodo.13757090](https://doi.org/10.5281/zenodo.13757090). Julie Bordier, Jean-Damien Généro, Eduardo Camero Santos, Justine Chainiau, Jean-Paul Rehr, Clément Carnielli, Noémie Lacroix and Pauline Gomes. The [Creative Commons Attribution 4.0 license](https://creativecommons.org/licenses/by/4.0/) is recorded both in the Zenodo deposit and in the included HTR-United YAML. Original manuscript, Archives municipales de Lyon, AML CC1, Livre du Vaillant de Lyon, 1388. The README identifies Édouard Philipon's 1927 edition as a source for the corrected transcription. Work funded by Biblissima+ and ATRIUM. The included study images are grayscale crops, 81 percent scale, JPEG quality 86. The transcription is adapted as word selections and integer readings.

Use Python 3.11 and Pillow 11.3.0. From the task root, run `python3.11 -B authoring/generate.py EMPTY_OUTPUT SOURCE` with two separate paths. Prepare SOURCE from the original data.zip by naming the following image and ALTO pairs as listed. The generator writes the task components to a fresh output directory. The packaged prompt also includes the common JSON file constraints.

- A and B use 19.jpg with 20.xml, mss2_22v-23r.
- C uses 22.jpg with 21.xml, mss2_23v-24r.
- D uses 16.jpg with 15.xml, AC069123_CC0001_047.

Each short text is checked against the designated lines and all selected text and amount rectangles must lie inside the corresponding study crop. ALTO amounts include private-use characters for currency and superscript overstrikes for the raised multiplier. Amounts were interpreted directly, not inferred by solving a total. The notes reproduce the individual source readings for verification. Markup around struck words in the main text is separate from cancellations in the right column. Differences from applying modern French spellings are intentional. The source offers scholarly supervision rather than independent verification by two readers. The question uses only account assessments and historical names, without modern identity information.
