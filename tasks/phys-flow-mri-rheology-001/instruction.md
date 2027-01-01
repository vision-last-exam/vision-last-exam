# Infer rheology from a measured velocity field

A steady, laminar, axisymmetric jet flows through a circular sudden-expansion nozzle. The working liquid has density **1099.3 kg/m³**. Its viscosity may vary with shear rate. You have calibrated, experimental phase-contrast MRI velocity images of its central meridional plane, but no rheometer data or pressure measurements. Recover the effective dynamic viscosity curve from the velocity field itself. This is a physical-inference task: the velocity images are observations, not images of viscosity.

The three aligned PNGs in `/workspace` are:

- `axial.png`: signed axial velocity, positive toward the right (increasing column index).
- `radial.png`: signed transverse velocity, positive toward increasing row index. On the half plane below the axis (row > 70) it is positive outward; above the axis its sign is reversed. Axisymmetric symmetry means azimuthal velocity is negligible.
- `lumen.png`: binary region of interest (white = liquid; black = outside). Use it to exclude walls and background. Velocity measurements near walls have partial-volume artifacts; the ROI is not a prescription for the exact no-slip boundary.

All images have 139 rows and 285 columns. The radial axis is row index 70 (zero-based), and the radial coordinate is `(row - 70) × 0.014/139` meters. Column spacing is `0.02231/285` meters. These are the calibrated uniform mesh spacings; the coordinate origin along the axis is arbitrary. Each velocity PNG is 16-bit, unsigned grayscale with **linear** intensity-to-velocity conversion `v = (pixel / 65535) × 0.5 - 0.25` m/s. Read the original image samples rather than display-scaled screenshots. The velocity images are noisy; they are not an exact solution of the fluid equations. Preserve the distinction between physical measurements and numerical derivatives.

Assume an incompressible, steady, generalized Newtonian fluid without externally applied body forces. Use the momentum balance, mass conservation, the cylindrical-coordinate geometry and the symmetric strain-rate tensor. The shear rate is `sqrt(2 D:D)`, with `D = (∇u + ∇uᵀ)/2`. Pressure is not observed; do not assume it is spatially constant. You may model the viscosity by a shear-thinning Carreau law `μ(γ)=μ∞+Δμ(1+(λγ)^2)^((n-1)/2)`, or another physically defensible continuous shear-viscosity relation. The four individual Carreau parameters are not required; they can be weakly identifiable from this single experiment.

Estimate effective dynamic viscosity at shear rates **50, 75, 125, and 175 s⁻¹**, all in the informative shear range of this experiment. Write `/workspace/answer.json` exactly in this structure, with your own finite positive numerical values (the example below is a placeholder):

```json
{"viscosity_mpa_s": {"50": 1.0, "75": 1.0, "125": 1.0, "175": 1.0}}
```

Values are in **mPa·s** (not Pa·s). The verifier compares the four values with a curve independently obtained from same-temperature steady-shear rheometry, using inclusive absolute tolerances of **3.0, 2.6, 2.3, and 2.1 mPa·s**, respectively. All four must be within tolerance for reward 1; individual correctness is reported. No extra files are required. Use the supplied observations, not internet search, external datasets or a memorized source-paper result.
