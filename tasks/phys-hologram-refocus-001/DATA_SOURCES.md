# Data Sources and Provenance (`phys-hologram-refocus-001`)

## Primary Source Dataset

- **Dataset Name**: Synthetic Inline Holographical Images v3 (224px Highly Diverse)
- **Author / Curator**: Gökhan Koçmarlı
- **Platform**: Hugging Face Datasets
- **Source ID**: `gokhankocmarli/inline-digital-holography-v3`
- **URL**: <https://huggingface.co/datasets/gokhankocmarli/inline-digital-holography-v3>
- **License**: MIT License (permissive open license allowing redistribution and derivative benchmarking)
- **Associated Reference**: Koçmarlı, G. (2026). *HoloPASWIN: Robust Inline Holographic Reconstruction via Physics-Aware Swin Transformers*, arXiv:2603.04926, and *Hologen v2* (<https://github.com/electricalgorithm/hologen>).
- **Optical Simulation Parameters (Dataset Card Verified)**:
  - Grid size: `224 x 224` pixels
  - Illumination wavelength $\lambda$: `532e-9` m (`532 nm`)
  - Sensor pixel pitch $\Delta x$: `4.65e-6` m (`4.65 um`)
  - Object-to-sensor propagation distance $z$: `0.02` m (`20.0 mm`)

## Original Downloaded Archive Checksums (SHA-256)

Four original Apache Parquet shard pairs were downloaded directly from `https://huggingface.co/datasets/gokhankocmarli/inline-digital-holography-v3/resolve/main/` covering four camera noise configurations (`no_noise`, `shot_noise`, `read_noise`, `dark_current_noise`):

| Original File | Noise Configuration | SHA-256 |
|---|---|---|
| `ground_truth_0000.parquet` | `no_noise` | `14350f7e86098b53bcc779fbcbcb38ddc34e775fb871efc6cb58824ba24f1372` |
| `hologram_0000.parquet` | `no_noise` | `7fc034ad84fad593db71f100e09d3a8730e1eda097d92db57b65d4f2573ffc2e` |
| `ground_truth_0025.parquet` | `shot_noise` | `33013519fc5fe38ddb5e69909e235156e220d1e4bd93b0350da8661afafd58eb` |
| `hologram_0025.parquet` | `shot_noise` | `64d25849194f55150208baf48cfdedc1be13c2cdae01e14560561a9458c7ec1b` |
| `ground_truth_0050.parquet` | `read_noise` | `98c8d2f002284f29fcad5a1c2375c41a4f8c00473e7f82fa39618860aa0b286d` |
| `hologram_0050.parquet` | `read_noise` | `febb8a0de847f7e4a4171f6e4b7b83783f70d116b75e54624e1d34e21f6f0bb0` |
| `ground_truth_0063.parquet` | `dark_current_noise` | `7869f5c871a2095ed7ea4104e3ce42f5c4f809f1887b7fa1f3a69add52387803` |
| `hologram_0063.parquet` | `dark_current_noise` | `21ba274e87255a522190427d694e3c6cbb0867159d76320dddbe2604f592527b` |

## Case Selection and Lossless Conversion Steps

1. **Physics verification**: Forward Angular Spectrum propagation from `ground_truth_0000.parquet` matched `hologram_0000.parquet` with Pearson $r > 0.99998$, and backward propagation from $\sqrt{I}$ matched `reconstructed_0000.parquet` phase with $r = 1.000000$.
2. **Unambiguous quality filtering**: Across the four shards (1,000 candidate samples), we selected ten completely distinct scenes (`sample_id mod 3125` all distinct) meeting strict physical unambiguity criteria:
   - Strictly isolated, non-overlapping micro-objects (`5` distinct connected components with zero overlap and zero border contact, minimum border margin $\ge 5$ px, minimum inter-object centroid separation $\ge 26$ px).
   - Clear runner-up margins for distinguished targets: largest-area margin $\ge 14.9\%$, highest-phase margin $\ge 0.044$ rad, most-elongated aspect ratio $\ge 1.80$ with margin $\ge 0.13$.
   - In all 10 cases, the largest-area object is distinct from the highest-phase object, preventing raw-intensity bullseye shortcuts.
   - Balanced across all four camera noise regimes and shuffled in case order (`holo_01`..`holo_10`).
3. **Lossless PNG export & anonymization**: Raw integer sensor intensity values (spanning `610` to `1764` across all 10 selected frames) were multiplied by an exact bit-shift factor of `32` (`<< 5`, range `19520` to `56448`, zero clipping, zero offset bias, mathematically invariant under linear optical amplitude normalization $\sqrt{32 I} = \sqrt{32}\sqrt{I}$) and written via OpenCV as lossless 16-bit single-channel PNGs (`mode=I;16`) with zero EXIF/tEXt metadata chunks.
4. **Ground truth extraction**: Exact object centroids, pixel areas, inertia-equivalent ellipse major/minor diameters, orientations, and mean phase shifts were computed directly from the complex object-plane arrays (`real + 1j * imag`) in the corresponding `ground_truth_*.parquet` shards.

### Selected Case Manifest

| Case ID | Source Shard | Noise Regime | Sample Index in Shard | Global Index | Raw Intensity Range | Asset PNG SHA-256 |
|---|---|---|---|---|---|---|
| `holo_01` | `0050` | `read_noise` | `73` | `12573` | `[703, 1310]` | `2935b7b7943c29e14dce650662898441ebdff5beeb771ad6c30157636eef0abe` |
| `holo_02` | `0000` | `no_noise` | `50` | `50` | `[709, 1516]` | `418f33c88578ee8d59e9995f164c39110df4c342eb3bc01dcebea7b38de4fed6` |
| `holo_03` | `0063` | `dark_current_noise` | `103` | `15853` | `[671, 1600]` | `de396036205a49f48e8160c282ea64895ba8070c71c8b6b87140cd07c394db57` |
| `holo_04` | `0025` | `shot_noise` | `1` | `6251` | `[610, 1678]` | `6b9926db4102a9bbf2a049cccb048119234567e5c2fc8088ed9df033e58f78a0` |
| `holo_05` | `0000` | `no_noise` | `88` | `88` | `[684, 1362]` | `a5d209453d34d57a3fcc365e298c9eadfbd011e369c7044cd4576ed53ed23055` |
| `holo_06` | `0063` | `dark_current_noise` | `160` | `15910` | `[823, 1272]` | `655aa21456275ee63a08b729daec0b84d6c33f33ee1dddc0038f3e5519ed1e2a` |
| `holo_07` | `0050` | `read_noise` | `208` | `12708` | `[620, 1564]` | `55acef516efaaafba51dd570a6b187a8b2376f5f20ee1c2ecce2e56c26303a30` |
| `holo_08` | `0025` | `shot_noise` | `212` | `6462` | `[677, 1764]` | `f2fe99cbd2c9c23c6993b176c00f4c3b46baf4f5fa00a6db0762219794e8e849` |
| `holo_09` | `0000` | `no_noise` | `238` | `238` | `[667, 1496]` | `3aed147c2c7db67693f8fa2dfe7a7f1a675cbe6831eabff23a58d597063d96ca` |
| `holo_10` | `0063` | `dark_current_noise` | `209` | `15959` | `[665, 1736]` | `ef018bbb822df51e92b02c271afadd7b2a87a2b9a05a60118d13794b2df6fcd5` |

- `optics.json` SHA-256: `2d640694b58ca5338efb9141db9d00b93b5b5ff4f0eaae0b805b117fc9c8adf4`

## Privacy, Face Policy, and Audio Attestation

- **Face Policy (`strict_zero_face`)**: Verified visually across all 10 raw holograms and all 10 reconstructed object planes (`inspect_selected_10.png`). All images contain purely synthetic physics diffraction patterns of abstract elliptical micro-objects. Zero human faces, zero human subjects, and zero personally identifiable information (PII) exist anywhere in the assets or metadata.
- **Audio (`audio_removed = true`)**: Static lossless grayscale PNG images and JSON metadata only; no audio streams exist.
