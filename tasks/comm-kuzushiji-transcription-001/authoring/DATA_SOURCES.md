# Data provenance and licensing

This task uses three real, unmodified corrected page images from the official **Japanese Historical Character Dataset / Kuzushiji Dataset** (日本古典籍くずし字データセット), DOI [10.20676/00000340](https://doi.org/10.20676/00000340). The dataset is published by the ROIS-DS Center for Open Data in the Humanities (CODH); its [source description and license](https://codh.rois.ac.jp/char-shape/#license) explicitly license the corrected scans and coordinate annotations under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The institution identifies annotations as human scholarly transcription, completed by trained transcribers with unreadable characters unassigned and ruby excluded. The source also explicitly consolidates common old-form kanji into modern forms and assigns standard kana Unicode to hentaigana.

Individual books and required credits (source book pages were checked):

| Neutral page | Book / official image | Credit |
|---|---|---|
| page_01.jpg | [源氏物語, 200010454](https://codh.rois.ac.jp/char-shape/book/200010454/), 200010454_00020_1 | 日本古典籍くずし字データセット（国文研所蔵／CODH加工）, DOI 10.20676/00000340 |
| page_02.jpg | [日本永代蔵, 200015843](https://codh.rois.ac.jp/char-shape/book/200015843/), 200015843_00086_1 | 日本古典籍くずし字データセット（国文研所蔵／CODH加工）, DOI 10.20676/00000340 |
| page_03.jpg | [鼎左秘録, 100249371](https://codh.rois.ac.jp/char-shape/book/100249371/), 100249371_00022_2 | 日本古典籍くずし字データセット（味の素食の文化センター提供／国文研・CODH加工）, DOI 10.20676/00000340 |

The exact supplied page JPEGs were extracted directly from the official CODH v2 per-book ZIP archives ([Genji](https://codh.rois.ac.jp/char-shape/dataset/v2/200010454.zip), [Nihon Eitaigura](https://codh.rois.ac.jp/char-shape/dataset/v2/200015843.zip), [Teisa Hiroku](https://codh.rois.ac.jp/char-shape/dataset/v2/100249371.zip)). All three supplied assets are byte-identical to their corresponding official JPEGs; their names were replaced by neutral archive IDs. The source license applies to those photographs, the extracted annotations, the column guide, ground truth and reference transcription (not relicensed under the evaluation harness MIT license).

The selected column membership and labels were initially obtained from the [Hugging Face COCO conversion](https://huggingface.co/datasets/Kotomiya07/kuzushiji-dataset-coco/tree/3950c79d9436372197663ebaf0fdd1b11603ee29), pinned to revision 3950c79d9436372197663ebaf0fdd1b11603ee29. Every one of the 183 character labels and original coordinate rectangles was directly matched to the independent official book coordinate.csv archive entries. All source metadata and hashes are recorded in tests/source_manifest.json. The source identifiers, reference strings, character-level boxes, manifests and evaluation files are not copied into the solver's environment. The solver sees only the three face-free scans, three sets of column-level rectangles, and instructions.

## Validation and reference construction

The benchmark gold uses the pinned mirror's official character labels and reading-column sequences. Independently, the reference answer was generated directly from the official CODH CSV files, selecting characters whose centers lie in the target column rectangles and ordering by vertical center. This geometric extraction uses neither the mirror's ordered character IDs nor the gold strings. It matched all 183 characters in order; the archive's decorative starting circle is not scored, leaving 182 reference characters. The page orientation and all target column rectangles were visually inspected. This is a source-and-geometry verification, not a blinded human transcription experiment.

The evaluator accepts normalized equivalent old/new characters, modern equivalents of unambiguous hentaigana, expanded iteration marks, ignored whitespace, punctuation and decorative circles. At most 5% overall CER and 10% per passage are required. The gold, guide, scoring thresholds, normalization and evaluator were frozen after source verification, before any model blind run.
