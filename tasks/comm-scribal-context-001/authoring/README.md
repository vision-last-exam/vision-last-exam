# Images and transcription

Historical Medical Library of The College of Physicians of Philadelphia, shelfmark 10a 135, Italy, mid-14th century. Two face-free text crops of pages 6025_0010-0 and 6025_0012-0. [OPenn catalog and public-domain declaration](https://openn.library.upenn.edu/Data/0027/html/cpp_10a_135.html) · [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/). The manuscript is cited solely as a palaeographic specimen.

Thibault Clérice, Alix Chagué, Malamatenia Vlachou Efstathiou and collaborators, [CREMMA Medii Aevi](https://github.com/HTR-United/CREMMA-Medieval-LAT/tree/292525969ad98380b398e6606a9c2a36d51913ae/data/Phi_10a135) · [authors, guidelines and license](https://github.com/HTR-United/CREMMA-Medieval-LAT/blob/292525969ad98380b398e6606a9c2a36d51913ae/htr-united.yml) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The two grayscale excerpts retain the original scale and were encoded without EXIF. The adaptation uses the project’s graphematic transcription policy, preserving written abbreviations and reducing signs to eight classes. An independent context window is built around each event without expanding its lexical meaning. For floating overmarks, the verifier also accepts the neighboring attachment positions. It gives partial credit for one uncertain base character. This task contains a different set of lines from the base-letter and indexed-position experiments.

## Reproduction

From the frozen directory linked above, save `6025_0010-0` and `6025_0012-0` as `10` and `12`, respectively, retaining the extensions `.jpg`, `.xml` and `.txt`. Use the ALTO XML files, excluding the separate `.chocomufin.xml` exports.

From the task root, run `python3.11 authoring/generate.py EMPTY_OUTPUT INPUT_DIRECTORY` with Pillow 11.3.0. The half-open crop boxes in source-image pixels are A (470, 2600, 3670, 3480) and B (455, 613, 3630, 1350). To check only the transcription and scoring, supply the four XML/TXT files and copy both packaged JPEGs from `environment/assets/` into the input directory. The generator uses those crops when present. Use a separate directory without A.jpg and B.jpg to regenerate images from scratch.

Compare the generated `gt.json` and `judge.py` with the files in `tests/`. The generated prompt excludes the packaging footer on JSON file limits. See [review evidence](verification.md) for the line references, trial scores and sensitivity checks.

SHA-256 of the six original inputs

    561d1241fd6ab4ad4c9416a5f56c63d95b8fc4418043ef5fd6231adebdcb2e25  10.jpg
    d13a36f20579d80f1bf6d206d3a37be144765debbf5806023c9206445971eda0  12.jpg
    d7668af96ac579c3f940262e2e31dfd3bdeef8aaede950f61859130d998affb0  10.xml
    f5d63a87910c6ff811d880b3120e004243825e749f1bed87c16221081b1f5b60  12.xml
    1fe32e752a033ebcf52056fa2278c2f8c04ed83074b874acb31fa53eb815d9e1  10.txt
    a4d774dfc07f5788e0229391702d75fc84b64168c5916e679fafac74616ece58  12.txt
