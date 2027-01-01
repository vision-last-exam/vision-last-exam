# Provenance -- `geo-coral-labyrinth-001`

- **Source**: CoralCache Coral Core Image Dataset, DeCarlo et al., *Limnol. Oceanogr. Methods* 23(2), 97-116 (2025), `doi.org/10.1002/lom3.10661`, Zenodo `doi.org/10.5281/zenodo.17208911` (`CC-BY-4.0`, `hd1/Bermuda/*`). Single-facility Bermuda brain coral CT survey (`GE Medical Systems`, San Diego Imaging, `BONE` kernel, Feb-Mar 2018, rigidly aligned to `0.25 mm` isotropic voxels). 18 strictly disjoint colonies (`9 DLAB` *Diploria labyrinthiformis* + `9 PSTR` *Pseudodiploria strigosa*).
- **Media**: 10 silent `448x384` 6fps H.264 MP4s (37f, 6.17s, `9.0 mm` peel, `34 mm` interior disk, `-an`, `-map_metadata -1`) + 18 stripped `360x360` `L` PNGs (`30x30 mm` deep core `d=29-59 mm`, `20 mm` blind wall, `3.08 MiB` total). `strict_zero_face`, zero core edges/labels.

## Query Clips (10)

|Clip|GT|Cl|Col|z0|Roll|Regime|
|---|---|---|---|---|---|---|
|clip_01|section_M|B|DLAB14|583|150|R-sweeping Y-corridor|
|clip_02|section_D|A|DLAB12|490|150|narrow converging V-cup|
|clip_03|section_O|C|PSTR4|714|150|inverted-U vault + bends|
|clip_04|section_I|A|PSTR3|592|0|suspended upper U-cup|
|clip_05|section_B|B|PSTR10|373|120|3 R-curved diag ribbons|
|clip_06|section_K|C|DLAB1|726|270|L-arch + R diag U-trough|
|clip_07|section_R|B|PSTR12|536|90|L-sweeping ribbons + fork|
|clip_08|section_E|C|PSTR2|336|180|central S-hook + arches|
|clip_09|section_P|A|DLAB9|588|180|X/inverted-Y pinch saddle|
|clip_10|section_G|B|DLAB11|696|60|R-bending twin ribbons|

## Unused Disjoint Decoys (8)

|Sec|Cl|Col|z0(r)|Sec|Cl|Col|z0(r)|
|---|---|---|---|---|---|---|---|
|section_A|A|DLAB10|444(240)|section_J|C|PSTR6|815(270)|
|section_C|C|DLAB6|359(240)|section_L|B|PSTR5|774(180)|
|section_F|B|DLAB15|353(210)|section_N|A|DLAB13|362(0)|
|section_H|A|PSTR9|519(330)|section_Q|C|PSTR11|641(330)|
