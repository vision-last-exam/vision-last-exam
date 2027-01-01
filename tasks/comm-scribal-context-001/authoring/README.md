# Images and transcription

Historical Medical Library of The College of Physicians of Philadelphia, shelfmark 10a 135, Italy, mid-14th century. Two face-free text crops of pages 6025_0010-0 and 6025_0012-0. [OPenn catalog and public-domain declaration](https://openn.library.upenn.edu/Data/0027/html/cpp_10a_135.html) · [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/). The manuscript is cited solely as a palaeographic specimen.

Thibault Clérice, Alix Chagué, Malamatenia Vlachou Efstathiou and collaborators, [CREMMA Medii Aevi](https://github.com/HTR-United/CREMMA-Medieval-LAT/tree/292525969ad98380b398e6606a9c2a36d51913ae/data/Phi_10a135) · [authors, guidelines and license](https://github.com/HTR-United/CREMMA-Medieval-LAT/blob/292525969ad98380b398e6606a9c2a36d51913ae/htr-united.yml) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The two grayscale excerpts retain the original scale and were encoded without EXIF. The adaptation uses the project’s graphematic transcription policy, preserving written abbreviations and reducing signs to eight classes. An independent context window is built around each event without expanding its lexical meaning. The supplied anchors disambiguate every attachment, including floating bars. Each is the count of normalized base letters before one mark. The solver must supply all sign codes and letters without an edit budget.

Run `python3 -B authoring/generate.py EMPTY_OUTPUT` with the supplied ALTO and TXT records. This reuses the task JPEGs. For a fresh crop, pass a second directory containing 10.jpg and 12.jpg alongside the XML and TXT files. The XML and TXT records come from the same release.

SHA-256 of the six original inputs


    561d1241fd6ab4ad4c9416a5f56c63d95b8fc4418043ef5fd6231adebdcb2e25  10.jpg
    d13a36f20579d80f1bf6d206d3a37be144765debbf5806023c9206445971eda0  12.jpg
    d7668af96ac579c3f940262e2e31dfd3bdeef8aaede950f61859130d998affb0  10.xml
    f5d63a87910c6ff811d880b3120e004243825e749f1bed87c16221081b1f5b60  12.xml
    1fe32e752a033ebcf52056fa2278c2f8c04ed83074b874acb31fa53eb815d9e1  10.txt
    a4d774dfc07f5788e0229391702d75fc84b64168c5916e679fafac74616ece58  12.txt

Run `python3 -B authoring/audit.py` for an independent source check.
