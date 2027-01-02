# Spaceborne X-Ray Photon-Counting Hyperspectral Cube Decomposition & Net Ejecta/Continuum Spectroscopy

In `/workspace/videos/C01.mp4` through `/workspace/videos/C12.mp4` and `/workspace/xray_queries.json`, you are given **12 sixty-four-channel 3D `(x, y, E)` X-ray photon-event cubes** observed by the Advanced CCD Imaging Spectrometer (ACIS) aboard a grazing-incidence Wolter Type-I X-ray space telescope across supernova remnants, pulsar wind nebulae, young stellar clusters, relativistic quasar jets, and galaxy clusters. Each cube has undergone an independent unknown dihedral sky transformation (`D_4` mirror/rotation) and off-center framing.

---

## 1. Telemetry Cube Encoding

Each silent video `C01.mp4`–`C12.mp4` has **64 frames** (`t = 0, 1, ..., 63`) of spatial resolution `384 x 384` pixels (`x in [0, 383]` left-to-right, `y in [0, 383]` top-to-bottom):

- **Pulse-height energy grid:** Frame `t` covers the `0.10 keV` (`100 eV`) photon-energy channel `[0.55 + 0.10*t, 0.65 + 0.10*t) keV`, with channel midpoint
  $$E_t = 0.60 + 0.10\,t\;\text{keV}, \qquad t \in \{0, 1, \dots, 63\}\;\;([0.55,\; 6.95)\;\text{keV}).$$
- **Anscombe Poisson variance-stabilizing intensity mapping:** Grayscale pixel luminance $I_t(y, x) \in [0, 255]$ encodes linear photon counts $C_t(y, x)$ via
  $$I_t(y, x) = \operatorname{round}\!\left(255 \cdot \sqrt{\frac{C_t(y, x)}{C_{\max}}}\right), \qquad C_t(y, x) = C_{\max} \left(\frac{I_t(y, x)}{255}\right)^2,$$
  where `c_max_counts` ($C_{\max}$) for each cube is given in `/workspace/xray_queries.json`.

---

## 2. Coupled Astrophysical Objectives

### Part A — Global Cube Decomposition (`cubes`: `C01`–`C12`)

For each cube `C01`–`C12`, isolate the **primary extended X-ray system** (the dominant connected extended nebula, supernova remnant shell, or intracluster halo, excluding detached background field point sources outside the primary extended footprint) and determine:

1. `has_interior_compact_continuum` (`bool`): `true` if and only if the primary extended X-ray system hosts an embedded PSF-scale **compact continuum-dominated point source** (such as a rotation-powered pulsar, magnetar, thermally emitting compact central neutron star, ionizing core star, or active galactic nucleus) whose local background-subtracted net spectrum is **continuum-dominated** rather than line-dominated shocked ejecta; `false` otherwise (pure shocked-ejecta supernova remnants, smooth Bremsstrahlung cluster cores without a PSF point nucleus, or fields whose only continuum point source lies outside the primary extended remnant).
2. `compact_continuum_xy` (`[x, y]` list of two floats with `0 <= x, y < 384`, or `null`): pixel coordinates `[x, y]` of that interior compact continuum source (within `4.5 px` Euclidean error) when `has_interior_compact_continuum` is `true`, or `null` when `false`.
3. `diffuse_median_energy_kev` (`float` in `[0.0, 20.0]`): interpolated 50th-percentile photon energy (in `keV` across `[0.55, 6.95) keV`) of the **net extended diffuse emission** — obtained by integrating linear photon counts over the primary extended emission footprint **after excising `r <= 10 px` around `compact_continuum_xy` (when present)** and **subtracting area-scaled outer detector sky background**.
4. `has_diffuse_fe_k_line` (`bool`): `true` if the net extended diffuse spectrum exhibits a statistically significant **Iron K-shell emission complex** inside `[6.02, 6.78] keV` (covering both rest-frame `6.40–6.70 keV` Fe K and moderately redshifted intracluster `Fe XXV` emission) above the extrapolated `[4.30, 5.85] keV` continuum; `false` otherwise.

### Part B — Localized Net Spatio-Spectral Probes (`spectral_probes`: `P01`–`P36`)

`/workspace/xray_queries.json` lists **36 target coordinates** `P01`–`P36` (`cube_id`, `pixel_x`, `pixel_y`) spanning chemically stratified supernova ejecta knots, outer synchrotron shock filaments, compact relativistic cores, crowded stellar doubles, diffuse-halo-embedded sources, and off-axis grazing-incidence PSF sources.

At each probe, extract the **local background-subtracted net source spectrum** $N_{\text{net}}(E_t)$ (adapting to local PSF size while masking neighboring compact sources and bright adjacent shell sectors out of the local background annulus) and report:

1. `dominant_spectral_feature` (`string`), one of the 4 primary emission classes:
   - `"O_VIII"` (`[0.58, 0.72] keV` H-like Oxygen K$\alpha$),
   - `"Fe_L_Ne"` (`[0.78, 1.12] keV` Iron L-shell / Neon IX–X complex),
   - `"Si_XIII"` (`[1.76, 1.98] keV` He-like Silicon K$\alpha$ complex),
   - `"continuum"` (when continuum-subtracted atomic line flux across those 3 primary complexes accounts for `< 24%` of positive net photon counts or no complex reaches `EW >= 0.18 keV` at `SNR >= 4.5`).
   When line-dominated, select the significant (`SNR >= 4.5`) atomic complex with the largest **continuum-normalized Equivalent Width** $\mathrm{EW}_k = \int_{E_{0,k}}^{E_{1,k}} \frac{\max(0,\, N_{\text{net}}(E) - B_{\text{cont}}(E))}{B_{\text{cont},k}}\,dE$.
2. `net_hardness_ratio` (`float` in `[-1.0, 1.0]`):
   $$\mathrm{HR}_{\text{net}} = \frac{H_{\text{net}} - S_{\text{net}}}{H_{\text{net}} + S_{\text{net}}},$$
   where $S_{\text{net}}$ sums positive net counts over soft channels `t = 0..14` (`[0.55, 2.05) keV`) and $H_{\text{net}}$ sums positive net counts over hard channels `t = 15..63` (`[2.05, 6.95) keV`).
3. `net_median_energy_kev` (`float` in `[0.0, 20.0]`): interpolated 50th-percentile photon energy (in `keV`) of the positive net spectrum across `[0.55, 6.95) keV`.

---

## 3. Output Format & Evaluation Criteria

Write `/workspace/answer.json` matching this exact schema (synthetic placeholder values shown):

```json
{
  "cubes": {
    "C01": {
      "has_interior_compact_continuum": true,
      "compact_continuum_xy": [140.0, 220.0],
      "diffuse_median_energy_kev": 1.850,
      "has_diffuse_fe_k_line": false
    }
  },
  "spectral_probes": {
    "P01": {
      "dominant_spectral_feature": "Si_XIII",
      "net_hardness_ratio": -0.350,
      "net_median_energy_kev": 1.860
    }
  }
}
```

A submission receives binary **`reward = 1`** if and only if **both** conditions hold:
- **At least `10 / 12` cubes** pass all cube checks (`has_interior_compact_continuum` exact, `compact_continuum_xy` within `<= 4.5 px` or exact `null`, `diffuse_median_energy_kev` within `<= 0.09 keV`, and `has_diffuse_fe_k_line` exact);
- **At least `31 / 36` spectral probes** pass all probe checks (`dominant_spectral_feature` exact, `net_hardness_ratio` within `<= 0.12`, and `net_median_energy_kev` within `<= 0.16 keV`).
