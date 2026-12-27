Six co-registered synthetic white-light reflection micrographs of a silicon sample show a patterned SiO2 thin film at six illumination/viewing polar angles.

- Input images: `/workspace/film_00deg.png`, `film_10deg.png`, `film_20deg.png`, `film_30deg.png`, `film_40deg.png`, `film_50deg.png` (each 1024 × 768, 8-bit RGB; the number is the polar angle θ₀ in degrees).
- Output file: `/workspace/answer.json`

All six images use the same camera exposure and are pixel-aligned: pixel (x, y) in every image corresponds to the same point of the sample. The 16-pixel-wide border around each image exposes bare silicon (oxide thickness 0 nm). Six circular test pads, each a 96-pixel-diameter disc, lie in a horizontal row with pixel centers (160, 384), (300, 384), (440, 384), (580, 384), (720, 384), (860, 384). The sample field between pads has a uniform 20 nm native oxide.

The film is SiO2 (refractive index n = 1.46) on a semi-infinite Si substrate (n_Si = 3.9) in air (n = 1). For a film thickness h and light polar angle θ₀ in air, Snell's law gives sin θ₀ = n sin θ_t, and the single-layer reflectance at wavelength λ is

\[
\beta=\frac{2\pi n h \cos\theta_t}{\lambda},\qquad
r_{01}=\frac{1-n}{1+n},\qquad
r_{12}=\frac{n-n_{\mathrm{Si}}}{n+n_{\mathrm{Si}}},\qquad
R(\lambda,h,\theta_0)=\left|\frac{r_{01}+r_{12}e^{2i\beta}}{1+r_{01}r_{12}e^{2i\beta}}\right|^2 .
\]

The camera's three linear channel responses are

\[
C_c=\frac{\int_{400}^{700} S_c(\lambda)\,R(\lambda,h,\theta_0)\,d\lambda}{\int_{400}^{700} S_c(\lambda)\,d\lambda},\qquad c\in\{R,G,B\},
\]

using Gaussian spectral sensitivities S_R, S_G, S_B centered at 610, 545, and 465 nm with standard deviations 38, 42, and 35 nm (uniform white illumination). Pixel values are sRGB-encoded (IEC 61966-2-1) linear values gain × C_c, with one unknown fixed exposure gain shared by all six images; the bare-silicon border provides the thickness-0 exposure reference. Small sensor noise is present.

Each pad has a uniform oxide thickness

\[
h_i = 100\ \text{nm} + 8\ \text{nm} \times d_i,\qquad d_i\in\{0,1,\ldots,9\},
\]

where d_i is the i-th digit of a six-digit code, numbered left to right. The 8 nm steps are far below what can be judged by eye; recover them using the six-angle reflectance data.

Write a JSON object to `/workspace/answer.json` with exactly one field:

```json
{
  "code": "<six-digit string>"
}
```

The answer is scored 1 if and only if the six-character string is exactly the six digits (after stripping whitespace); malformed JSON, extra keys, non-string values, or wrong codes score 0.