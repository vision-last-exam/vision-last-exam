## Recovering the visit

The source record links by participant, eye and visit. In the original FOCTAIR directory the angiogram belongs to the study eye, folder 3, INICIAL. Its corresponding superficial 3 × 3 mm image is field 22. The other scan of this eye is field 19, from FINAL. These labels are independent of any image-derived score.

Recover both plausible fields using the curved superior vessels and the fan of inferior branches, compensating for translation, scale and rotation. Suppress diffuse dye background before tracing. Global similarity alone favors 19. The weak local branches must also fit. Compare the consistency of offsets across separate vessel neighborhoods after common similarity fitting. Field 22 has more consistent alignment, particularly at the lower branch bends. The ranking persists for 99 of 108 window, smoothing and search combinations. The smaller residual around one coherent geometry selects 22. No auxiliary scan or visit timestamp is needed.

For the matching field, the estimated center in dye_A.png is near (765.5, 733.5), scale about 0.9375 dye pixels per flow pixel, with 2 degrees counterclockwise rotation. Origin is the upper-left pixel center with x right and y down. At that geometry the oracle resamples the dye image and measures independent clipped band-pass correlation for every field. Only the recorded field index is scored.
