# Provenance and attribution

## Images

These crops derive from NASA/ESA Hubble Space Telescope observations of MACS J1149.5+2223, retrieved through the Mikulski Archive for Space Telescopes (MAST), Space Telescope Science Institute (STScI). The Association of Universities for Research in Astronomy, Inc. operates STScI under NASA contract NAS 5-26555.

Credit the HST Frontier Fields Science Products Team, A. M. Koekemoer, J. Mack, J. Lotz, J. Anderson, R. Avila, E. Barker, D. Borncamp, H. Gunning, B. Hilbert, H. Khandrika, R. Lucas, C. Martlin, S. Ogaz, B. Porterfield, M. Robberto and B. Sunnquist. See the [program and requested acknowledgements](https://archive.stsci.edu/prepds/frontier/), [Lotz et al. 2017, ApJ 837, 97](https://doi.org/10.3847/1538-4357/837/1/97) and [Koekemoer et al. 2014, AAS 223, 254.02](https://ui.adsabs.harvard.edu/abs/2014AAS...22325402K/abstract).

- [MACS J1149 data products](https://archive.stsci.edu/prepds/frontier/macs1149.html) and [HST v1.0 epoch 2 directory](https://archive.stsci.edu/pub/hlsp/frontier/macs1149/images/hst/v1.0-epoch2/). The exact ACS 30 mas self-calibrated F435W, F606W and F814W science mosaic URLs, WCS parameters and SHA-256 digests for the original cutouts and PNG files are in `provenance.json`.
- Only F606W is a solver input. The two other mosaics support optional inspection and prior pilot designs. Changes include a common integer crop, transposition and a 16-bit asinh intensity encoding. Headers and identifiers were omitted from the solver assets. The image arrays have no labels added. The PNGs store the quantized values losslessly.
- [MAST data use policy](https://archive.stsci.edu/publishing/data-use) covers public NASA data and describes [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for community high-level science products. We retain creator and archive credit and describe modifications under that attribution standard. The legacy product page provides acknowledgement instructions without a separate per-file license tag. Keep these credits with any redistribution. No endorsement is implied.

## Reference positions

Numerical sky positions and feature identities are from [Treu et al. 2016, ApJ 817, 60, Table 4 and Fig. 3](https://doi.org/10.3847/0004-637X/817/1/60) ([author manuscript, pp. 9–10](https://esahubble.org/static/archives/releases/science_papers/ann1526a.pdf#page=9)). The source is a multi-team observational catalog. Individual knot centers and associations have measurement and interpretation uncertainty. The task distributes factual coordinates for the selected regions, with no reproduction of the paper's figures, text or PDF.

The task uses the images and positions for research evaluation. This directory is for attribution and review and must stay outside the solver's workspace.
