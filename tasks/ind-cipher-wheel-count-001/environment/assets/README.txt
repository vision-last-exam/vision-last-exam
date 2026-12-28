Data format
-----------
cipher_slices/ contains 419 lossless 16-bit grayscale PNG slices named
slice_0000.png through slice_0418.png. The pixel values were decoded from the
reconstructed CT stack without resampling or intensity changes (PNG mode
I;16, 417 rows x 191 columns).

Stack the PNGs in ascending filename index to obtain the volume

    volume[slice_index, row, column], shape [419, 417, 191]

Pixel spacing is 0.155109 mm in all three axes. The six coaxial wheels lie in
distinct planes perpendicular to the column axis (the 191-column horizontal
axis of each slice).

Data attribution and provenance are recorded in the task's NOTICE file.
