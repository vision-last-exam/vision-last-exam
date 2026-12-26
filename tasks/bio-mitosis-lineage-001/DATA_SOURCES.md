# Data Sources & Provenance — `bio-mitosis-lineage-001`

## Primary Source Dataset

- **Dataset**: Cell Tracking Challenge (CTC) — `Fluo-N2DL-HeLa` (2D fluorescence live-cell microscopy of HeLa cells stably expressing H2B-GFP)
- **Official Download URL**: `https://data.celltrackingchallenge.net/training-datasets/Fluo-N2DL-HeLa.zip`
- **Archive Size**: 199,619,862 bytes (~190.4 MiB)
- **Archive SHA-256**: `35dd99d58e071aba0b03880128d920bd1c063783cc280f9531fbdc5be614c82e`
- **License**: Creative Commons Attribution 4.0 International (`CC-BY-4.0`), per the official Cell Tracking Challenge dataset licensing policy
- **Biological Origin**: Live HeLa cell nuclei expressing histone H2B-GFP acquired by the MitoCheck Consortium (EMBL Heidelberg; Neumann et al., *Nature* 2010), curated with expert manual tracking lineage annotations (`01_GT/TRA/`) and silver-truth full-nucleus segmentation annotations (`01_ST/SEG/`) by the Cell Tracking Challenge organizers.

## Formal Citations

1. Ulman, V., Maška, M., Magnusson, K. E. G., Ronneberger, O., Haubold, C., Harder, N., Matula, P., Matula, P., Svoboda, D., Radojevic, M., Smal, I., Rohr, K., Jaldén, J., Blau, H. M., Dzyubachyk, O., Lelieveldt, B., Xiao, P., Li, Y., Cho, S.-Y., Dufour, A. C., Olivo-Marin, J.-C., Reyes-Aldasoro, C. C., Solis-Lemus, J. A., Bensch, R., Brox, T., Stegmaier, J., Mikut, R., Wolf, S., Hamprecht, F. A., Esteves, T., Quelhas, P., Demirel, Ö., Malmström, L., Jug, F., Tomancak, P., Meijering, E., Muñoz-Barrutia, A., Kozubek, M., & Ortiz-de-Solorzano, C. (2017). **An objective comparison of cell-tracking algorithms.** *Nature Methods*, 14(12), 1141–1152. DOI: `10.1038/nmeth.4473`
2. Maška, M., Ulman, V., Delgado-Rodriguez, P., Gómez-de-Mariscal, E., Nečasová, T., Guerrero Peña, F. A., Ren, T. I., Meyerowitz, E. M., Scherr, T., Löffler, K., Mikut, R., Guo, T., Wang, Y., Allebach, J. P., Bao, R., Al-Shakarji, N. M., Rahmon, G., Toubal, I. E., Palaniappan, K., Lux, F., Matula, P., Sugawara, K., Magnusson, K. E. G., Acs, L., Hollandi, R., Di, V., Horvath, P., Goodman, A., Carpenter, A. E., & Ortiz-de-Solorzano, C. (2023). **The Cell Tracking Challenge: 10 years of objective benchmarking.** *Nature Methods*, 20(7), 1010–1020. DOI: `10.1038/s41592-023-01879-y`
3. Neumann, B., Walter, T., Hériché, J.-K., Bulkescher, J., Erfle, H., Conrad, C., Rogers, P., Poser, I., Held, M., Liebel, U., Cetin, C., Sieckmann, F., Pau, G., Kabbe, R., Wünsche, A., Satagopam, V., Schmitz, M. H. A., Chapuis, C., Gerlich, D. W., Schneider, R., Eils, R., Huber, W., Peters, J.-M., Hyman, A. A., Durbin, R., Pepperkok, R., & Ellenberg, J. (2010). **Phenotypic profiling of the human genome by time-lapse microscopy reveals cell division genes.** *Nature*, 464(7289), 721–727. DOI: `10.1038/nature08869`

## Derived Task Assets & Processing

- **Selected Sequence & Temporal Window**: Training sequence `01`, contiguous raw frames `t030.tif` through `t089.tif` (`60` frames at 30-minute sampling intervals = 29.5 hours of live mitosis dynamics), re-indexed 0-based as `frames/frame_000.png` through `frames/frame_059.png`.
- **Spatial Resolution**: Original native resolution preserved without resizing or cropping (`1100 × 700` pixels).
- **Lossless Frame Encoding**: Raw 16-bit signed-offset fluorescence counts (`min = 32995`, `max = 36863` across frames `030..089`) were mapped deterministically via a single global variance-stabilizing square-root (Anscombe-style) tone curve `u8 = round(255 * sqrt(clip((I - 33000) / (36864 - 33000), 0, 1)))` and saved as lossless 8-bit grayscale PNGs (`compression = 9`). This global, monotone mapping preserves both low-expression interphase nuclei and high-intensity mitotic metaphase plates without clipping or lossy video artifacts.
- **Seed Specification (`environment/assets/queries.json`)**: Contains only frame-`0` centroids and bounding boxes for 20 interior seed nuclei ordered canonically by spatial reading order (`seed_01`..`seed_20`), with zero future-frame or lineage labels.
- **Ground Truth (`tests/gt.json` and `tests/final_instance_mask.png`)**: Derived strictly and automatically from official CTC Gold-Truth lineage records (`01_GT/TRA/man_track.txt` and `man_track030.tif`..`man_track089.tif`) paired 1-to-1 with official CTC Silver-Truth full-nucleus masks (`01_ST/SEG/man_seg089.tif`) for pixel-exact final-frame instance verification. Contains 20 seeded lineages (6 non-dividing, 10 single-division, 4 second-generation multi-division), 20 gold-truth mitosis events, and 40 living final-frame descendants.

## Privacy, Safety & Modality Compliance

- **Zero-Face Attestation (`face_policy = "strict_zero_face"`)**: All 60 images depict cultured microscopic HeLa cell nuclei under fluorescence microscopy. Zero human faces, human subjects, or personally identifiable information appear anywhere in the assets.
- **Audio Removal (`audio_removed = true`)**: Modality is silent `multi_image` lossless PNG frames with zero audio streams.
