# Which wear record belongs to each cutting edge?

A tool room has one tray of CNMG turning inserts. All 21 wear widths fall between two and three nose radii. Several inserts have the same recorded width or area. Return the original one-to-one assignment between the photographs and the microscope records.

The unmarked photographs in /workspace/specimens show the upper right corner of each flank at its original pixel scale. The cutting edge is roughly horizontal. The inspector excluded the rounded 0.4 mm nose. The worn region can include dark exposed material. Reflections can also extend beyond the region the inspector measured.

In /workspace/inspection.json, specimens gives the approximate scale in pixels per millimetre for each photograph. Each entry in cards contains three integer readings in this order.

- Maximum width of the wear land perpendicular to the cutting edge, in hundredths of a millimetre
- Projected area of the wear land, in hundredths of a square millimetre
- Perimeter of the traced wear land, in hundredths of a millimetre

The eight examples in /workspace/examples show other inserts with their measurement strokes overlaid in green in the paired *_trace.png files. For each example, the examples entry gives the scale followed by the same three readings.

Write /workspace/answer.json as a single UTF-8 JSON object. Use each specimen ID as a key exactly once, and each card ID as a string value exactly once. Use the IDs as written in inspection.json, without file extensions or added whitespace. Extra or duplicate keys are invalid. A correct assignment of the entire tray earns 1. Any other answer earns 0.
