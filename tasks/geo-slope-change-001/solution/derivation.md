# Finding a change footprint on a partly obscured slope

The second optical observation contains a bright cloud bank to the upper left and extensive shadow in the south. Neither should be interpreted as stripped vegetation. Smaller light patches survive on the upper-central and right-hand slopes, with short, irregular changes in the lower-left quadrant too. Compare vegetation contrast before and after to reduce illumination effects.

Take (NIR − red) / (NIR + red) before minus after. As a coarse cloud and shadow screen, set the difference to neutral where the red levels are at least 60 before or 80 after, or the infrared levels are at most 34 before or 31 after. These thresholds are approximate. The lower-return radar channel is sensitive to changes in vegetation volume scattering. Both removal of cover and exposure of different scattering surfaces can alter its magnitude. Use the absolute dB change, allowing either sign. Averaging over a few cells suppresses speckle.

Correlating those maps at fixed coordinates after two-pixel Gaussian smoothing gives 0.289 for 146, 0.164 for 132 and 0.146 for 36. The replay needs only the supplied pixels. It does not treat every optical change as a landslide or attribute every radar anomaly to the earthquake.

The reference comes from the source grid. The optical pixels sample the footprint of ascending radar record 523, upper left at longitude −74.05337649318439°, latitude 18.469987274570492°. Exactly one record has that grid. Rebuilding with authoring/rebuild.py assigns this pair to file 146. Neither the estimated contrast nor a human-drawn scar defines the key.
