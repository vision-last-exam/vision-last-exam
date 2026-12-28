Data format
-----------
cipher_slices/ contains 419 lossless 16-bit grayscale PNG slices named
slice_0000.png through slice_0418.png. They were converted from the real
reconstructed CT DICOM stack without changing pixel values (DICOM RescaleSlope
= 1, RescaleIntercept = 0; PNG mode I;16, 417 rows x 191 columns).

Stack the PNGs in ascending filename index to obtain the volume

    volume[slice_index, row, column], shape [419, 417, 191]

Pixel spacing is 0.155109 mm in all three axes. The six cipher wheels are
coaxial and lie in planes perpendicular to the column axis (the 191-column
horizontal axis of each slice).

Source
------
Deutsches Museum, Munich — 3D-Cipher project, Hagelin CD-57 (Inv. 2017-387),
Zenodo DOI 10.5281/zenodo.8095544. Creative Commons BY-SA 4.0 (dataset readme).
See ../NOTICE for full attribution.