# Provenance — art-jacquard-bitweave-001

- **Source:** Cleveland Museum of Art Open Access, accession 1988.1050, *Louisiana Purchase Exposition St. Louis 1904*, c. 1900-1925, silk jacquard weave, CC0. Public print JPEG 1834 x 3400.
- **Assets:** `top_inscription.png` (crop x=100..1730, y=80..980) and `bottom_inscription.png` (crop x=500..1740, y=3050..3310), lossless pixel crops from the museum JPEG converted to PNG; no resampling or synthetic edits. Crops exclude human figures/faces.
- **Ground truth:** exact woven inscription fields verified from the real pixels: top reads LOUISIANA PURCHASE EXPOSITION / ST. LOUIS / 1904; bottom reads FESTIVAL HALL / CENTRAL CASCADES and lower-right credit ANDERSON BROS / PATERSON, N.J. The matching is punctuation/case/whitespace-insensitive for genuine surface equivalence (e.g. ST. LOUIS vs ST LOUIS; N.J. vs NJ). This replaces the earlier synthetic BCD weave draft; no synthetic media remain.

## Review fix (2026-12-29): year 1904 was cropped off

- Reviewer comment asked where the year is. The previous `top_inscription.png` crop (`y=120..820`) stopped immediately below `ST LOUIS`, so `1904` was missing from the asset even though it is visible in the museum print.
- Re-cropped the lossless `top_inscription.png` directly from the museum JPEG at x=100..1730, y=80..980 (1630 x 900) so the complete `LOUISIANA PURCHASE EXPOSITION / ST. LOUIS / 1904` block is present, including the year digits. Bottom crop and GT values are unchanged.
