# Frozen source records

`source_records.json` preserves the source archive revision, original annotation SHA-256 values, exact frame-image SHA-256 values, source frame paths and captured source MOT rows, plus the hidden mapping from neutral query IDs to original expert IDs. Only the input images, frame manifest and initial anchor boxes appear in the solver Docker context.

`selection_report.json` reports full-trajectory calibration fixed before model trials. Source frames are preserved byte-for-byte and do not contain human faces or audio. The query selection is based on objective original annotation completeness/clear exits and independent image-only reference replay with a safety margin. No blind-model outputs were used for task selection or scoring.
