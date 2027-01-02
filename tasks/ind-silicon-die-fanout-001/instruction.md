# Multi-Layer Silicon Die Net Tracing and Driven Enhancement-Mode Transistor Gate Localization

Four pixel-registered brightfield optical micrographs (`1550 x 1550` JPEGs) from two disjoint interior logic regions (`die_a` and `die_b`) of a decapped and chemically delayered self-aligned silicon-gate NMOS integrated circuit die are provided in `/workspace/`:

| Region | Top-Metal Surface Micrograph | Delayered Substrate Micrograph | Resolution (`W x H`) |
| :---: | :--- | :--- | :---: |
| `die_a` | `/workspace/die_a_surface.jpg` | `/workspace/die_a_substrate.jpg` | `1550 x 1550` |
| `die_b` | `/workspace/die_b_surface.jpg` | `/workspace/die_b_substrate.jpg` | `1550 x 1550` |

Within each region, `*_surface.jpg` and `*_substrate.jpg` are pixel-aligned (`1:1` coordinate correspondence):
- **`*_surface.jpg`** shows the top-level aluminum metallization (`M1`, bright textured metallic ribbons with crisp dark edges), metal contact vias (dark square pits within `M1`), and underlying polysilicon routing tracks (narrow continuous stripes visible in the gaps between and beneath `M1` tracks).
- **`*_substrate.jpg`** shows the acid-delayered silicon substrate after top metal and polysilicon removal: raised n+ active-silicon diffusion islands outlined by crisp dark borders, square contact pits, subtle residual polysilicon routing tracks across the field oxide, and recessed **enhancement-mode MOSFET channel slots** where polysilicon strips masked n+ implantation across diffusion islands.

## Task Specification

Eight self-contained electrical nets (`N01` through `N08`, four in `die_a` and four in `die_b`) are specified below by a single starting seed pixel `(x, y)` located on one of each net's `M1` metal segments. Every queried net is **100% contained** within its `1550 x 1550` image (no trace of any queried net leaves the frame).

| Net ID | Region | Starting `M1` Seed `(x, y)` |
| :---: | :---: | :---: |
| `N01` | `die_a` | `(1183, 972)` |
| `N02` | `die_a` | `(974, 1081)` |
| `N03` | `die_a` | `(1028, 417)` |
| `N04` | `die_a` | `(1048, 260)` |
| `N05` | `die_b` | `(151, 1050)` |
| `N06` | `die_b` | `(537, 386)` |
| `N07` | `die_b` | `(793, 1077)` |
| `N08` | `die_b` | `(850, 1179)` |

For **each** queried net (`N01`–`N08`), trace its entire electrically connected multi-layer network starting from the given `M1` seed — following all branches through `M1` metal segments, `M1`-to-polysilicon contact vias, polysilicon routing strips, and any secondary `M1` islands electrically joined to the same net — and localize the exact center `(x, y)` of **every enhancement-mode NMOS transistor gate driven by that net**.

### Physical Rules (What to Report vs. Exclude)

- **Report (Driven Enhancement-Mode Transistor Gate)**: Every location where the traced net's **polysilicon strip** crosses completely over a **foreign active-silicon diffusion island**, creating a distinct recessed **channel slot/gap** in `*_substrate.jpg` that cleanly splits the diffusion island into two disconnected Source/Drain regions on opposite sides of the polysilicon gate (with no buried-contact pit connecting the gate polysilicon directly to either adjacent diffusion region).
- **Do NOT Report**:
  1. **Buried contacts** — small dark square contact pits directly tying the net's own polysilicon strip to its own diffusion region.
  2. **Depletion-mode pull-up loads** — where the net's polysilicon is shorted directly to one of the load's own diffusion terminals via an immediately adjacent buried-contact pit (rather than crossing a foreign diffusion island with no buried-contact short); note that depletion pull-up channels can also appear slotted in `*_substrate.jpg`, so the adjacent buried-contact self-shorting rule governs.
  3. **Source/Drain (driving or pass) transistors** — where the net's *diffusion* is crossed by a *different* net's polysilicon gate.
  4. **Metal-to-polysilicon / metal-to-diffusion contact vias**, or **`M1` metal overpasses** that cross polysilicon without a contact via.

### Unknown Fan-Out Counts and Negative Controls

Each queried net drives between **`0` and `6`** enhancement-mode transistor gates. **One or more queried nets drive `0` enhancement-mode transistor gates (negative controls)**; the exact per-net gate count is **not** disclosed.

## Coordinate Convention

- **`x`**: horizontal pixel coordinate (`0.0 <= x < 1550.0`, left to right).
- **`y`**: vertical pixel coordinate (`0.0 <= y < 1550.0`, top to bottom).
- Report the center `(x, y)` of each driven enhancement-mode transistor gate channel in the pixel coordinates of its region's `1550 x 1550` images.

## Output Format

Write your final answer as a single JSON object to `/workspace/answer.json` mapping each net ID (`N01`–`N08`) to a list of driven enhancement-mode transistor gate centers (empty list `[]` if the net drives zero enhancement-mode gates; order within each list does not matter). Placeholder values shown below:

```json
{
  "N01": [
    {"x": 100.0, "y": 200.0}
  ],
  "N02": [
    {"x": 300.0, "y": 400.0}
  ],
  "N03": [],
  "N04": [],
  "N05": [],
  "N06": [],
  "N07": [],
  "N08": []
}
```

## Verification

Reward is strictly binary (`1` or `0`). A net passes if and only if:
1. The number of predicted points **exactly equals** the true number of enhancement-mode transistor gates driven by that net (including `0` for negative-control nets, with zero false positives and zero missed gates), **and**
2. For positive nets, there exists a one-to-one bipartite matching between predicted points and ground-truth gate centers such that every matched pair satisfies Euclidean distance **`<= 18.0` pixels**.

You receive `reward = 1` if and only if **all 8 / 8 nets** pass simultaneously.
