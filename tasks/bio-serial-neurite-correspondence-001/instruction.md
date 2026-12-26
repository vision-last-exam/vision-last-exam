# Reconstruct neurite correspondence across serial electron microscopy sections

Three independent real serial-section mouse cortex electron microscopy fields are supplied. Each field contains 19 consecutive sections at 6 nm detector pitch in XY and 30 nm section spacing. Only the first and last section have expert-derived instance-label maps. The endpoint maps use independent anonymized local IDs: numeric equality between maps is not evidence of identity. The 17 intermediate sections have raw images but no label maps.

Read `/workspace/manifest.json`. It lists each field's ordered raw image paths (indices 0–18), endpoint map PNGs, and intermediate query points. Each `xy` pair is the zero-based pixel coordinate [x,y], x right and y down, in the specified raw section. Anchor PNGs encode 16-bit integer local neurite IDs; value 0 is background. Each queried landmark is on an interior point of a neurite whose annotated 3D instance continues to both endpoints. A neurite may have multiple separated cross-sectional components in one section, drift laterally, and have changing cross-sectional shape. Correspondence concerns 3D instance identity, not nearest 2D centroid or a synaptic connection.

For each query landmark, identify its corresponding start-anchor local label ID and end-anchor local label ID. For each supplied query pair, determine whether both landmarks belong to the same 3D neurite instance in that field. Write `/workspace/answer.json` with exactly this schema, replacing placeholders with all actual query/pair IDs:
```json
{"queries":{"<query_id>":{"start_id":12345,"end_id":54321}},"relations":{"<pair_id>":true}}
```
IDs must be exact integers from the corresponding maps; pair results must be JSON booleans. All identities and pair results are compared exactly with independent original expert 3D instance annotations; the verifier requires every correspondence to pass. Do not use external lookup. All required visual evidence is included.
