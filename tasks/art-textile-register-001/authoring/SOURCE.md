# Textile inspection record provenance

All three full-resolution plates are public-domain collection photographs from the Cleveland Museum of Art. The museum's [Open Access policy](https://www.clevelandart.org/open-access) applies the [CC0 1.0 dedication](https://creativecommons.org/publicdomain/zero/1.0/) to its designated public-domain images. No personal data or live subjects are present. Some woven decorations depict figures.

| Plate | Museum record | Dimensions | Original JPEG SHA-256 |
| --- | --- | --- | --- |
| A | [1968.232](https://www.clevelandart.org/art/1968.232) | 3400 × 2748 | a46f50fe0c90aaf8268ae9e4c199d50b1437b2f50748b9930f052bfb0cccd851 |
| B | [1982.17](https://www.clevelandart.org/art/1982.17) | 2888 × 3400 | c8c78807e885407e0abac1a2fba813f6a90411e9853449d368282f43ea51fe70 |
| C | [1968.231](https://www.clevelandart.org/art/1968.231) | 3400 × 1819 | 4a4a72dcec4c3c276158c5f3609a479b91af67c3727bdd968b54942eff984d5d |

The plates were renamed and JPEG application and comment segments removed. Decoded pixels were checked against the originals. No crops, masks, or resampling are applied to the plates. The photographs are preserved whole. The sampling plan targets comparable repeat units in the upper and lower bands of A and C and the hunting pattern of B.

This original benchmark simulates an inspection stage, a pair of optical heads, local grid distortions, sample order loss and misplaced readings. The photographs provide every channel measurement. The stage and second head displace the measurement centers relative to the intended survey points. The museum did not carry out these surveys. No claims about historical damage, manufacture or conservation are implied.

The acquisition program sets the true geometry, calibration and fault locations before extracting pixel measurements. It spans the allowed limits of each stage step across the eight surveys, so the shared calibration can be determined from the published bounds. Survey locations on repeat bands were checked for unique recovery. Independent reconstruction from the six input files gives exactly one joint answer, while deleting any one record restores ambiguity in the remaining coordinates. See [VALIDATION.md](VALIDATION.md) for the checks and [provenance.json](provenance.json) for the released file hashes.
