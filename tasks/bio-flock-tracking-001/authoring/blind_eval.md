# Blind Evaluation & Provenance Log — `bio-flock-tracking-001`

## 1. Local Static, Verifier, Oracle & Shortcut Checks

- `scripts/validate_tasks.py tasks/bio-flock-tracking-001`: **PASSED** (`0` errors, `0` warnings).
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan`: **PASSED** (`10/10` probes including `empty_file`, `malformed_json`, `null_root`, `wrong_root_type`, `nan`/`inf`/`-inf`, top-level & nested duplicate keys, and `huge_integer` overflow — all exit `0`, `reward = 0`).
- `scripts/audit_prompt_examples.py`: **PASSED** (`0` matching examples, `0` periodic series).
- Blind text-only shortcut probes (no video access):
  - Copy `init_center` directly: **`reward = 0`** (`0/29` sheep, `max_err = 418.89 px`).
  - Predict constant frame center `[360, 270]`: **`reward = 0`** (`0/29` sheep, `max_err = 248.87 px`).
- `Nop`: `reward = 0`; Bit-exact non-ML `Oracle` (`solution/solve.sh`): `reward = 1` (`4/4` clips, `29/29` sheep, `max_err = 15.14 px <= 16.0 px`, all inside 8 px-padded MOT boxes).

## 2. Ground Truth Provenance, Face-Free Trimming & Tolerance Tightening

- **Authoritative source:** European H2020 **ICAERUS** dataset (*Drone videos and their annotations of passing sheep*, Helary et al., [`zenodo:12094356`](https://doi.org/10.5281/zenodo.12094356), `CC-BY-4.0`), official **MOT 1.1** bounding-box track files (`MOT1.1_crop_23.11.23-{12,8,10,13}.zip`).
- **Exact clip ranges & `strict_zero_face` cleanup:** In clip order (`flock_01`..`flock_04`), the four `720×540 @ 9.0 fps` silent metadata-stripped clips cover flights `12`, `8`, `10`, and `13` over zero-based source frame ranges `48–84` (`37` frames), `12–65` (`54` frames), `30–95` (`66` frames), and `24–85` (`62` frames; `219` frames = `24.3 s` total). Trimming the first `12` frames of `flock_02` and first `4` frames of `flock_04` removed the shepherd exiting the bottom edge so **every single frame of all 4 clips contains zero human faces or people** (`strict_zero_face` visually verified). Frame-0 seeds (`seeds.json`) and final-frame targets (`tests/gt.json`) are taken directly from official MOT 1.1 `gt.txt` (1-based frame `- 1`, coordinates `× 0.5`); every seeded sheep maps uniquely to a continuous gap-free MOT track traversing `106.4–418.9 px`.
- **Tolerance tightening (`24.0 px` -> `16.0 px`):** Under the earlier `24.0 px` threshold, five neighbor-center substitutions at four targets still passed; tightening the threshold to **`16.0 px`** (plus `8 px`-padded MOT box) rejects all exact neighboring sheep centers (closest non-target labeled neighbor is `17.24 px`, selected targets are at least `32.32 px` apart) while comfortably covering our non-ML oracle's `15.14 px` worst error.

## 3. Airgapped Multi-Turn Frontier Blind Evaluation (`web_search = 0`)

| Model (Effort) | Bundle Version | Airgapped | Reward | Stop Reason | Turns | Wall Time | Tokens | Result Breakdown |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `claude-opus-5-5` (`xhigh`) | Revised face-free `16.0 px` (`v0.2.0`) | Yes (`web_search=0`) | **0** | `stop` | `24` | `561.84 s` | `428,184` | **`1 / 4` clips (`24 / 29` sheep, `max_err = 53.69 px`):** Passed `flock_03` (`5/5`, `12.09 px`), failed `flock_01` (`6/8`, `sheep_05` `19.80 px`, `sheep_07` `23.18 px`), `flock_02` (`8/10`, cascading along-corridor identity swaps: `sheep_02` jumped onto `sheep_03` at `53.69 px` error and `sheep_03` jumped `32.88 px` back), and `flock_04` (`5/6`, `sheep_05` `23.16 px`). |
| `gpt-6.3-astra` (`xhigh`) | Earlier `24.0 px` (`3436894`) | Yes (`web_search=0`) | **1** | `stop` | `37` | `651.02 s` | `1.10M` | Historical run on earlier `24.0 px` untrimmed clips (`29/29`, `max_err = 8.85 px`, confirming zero MOT GT ambiguity). |
| `claude-opus-5-6` (`xhigh`) | Earlier `24.0 px` (`3436894`) | Yes (`web_search=0`) | **1** | `stop` | `7` | `123.51 s` | `144K` | Historical run on earlier `24.0 px` untrimmed clips (`29/29`, `max_err = 6.46 px`). |

*(Prior 900 s timeout runs of `gemini-4-neon`/`mimo` are excluded and not counted as visual failures.)*
