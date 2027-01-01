# Theoretical Solvability & Physical Inference Chain (`phys-solar-cme-eruption-001`)

## Core Summary Table
| Verification Dimension | Result |
|---|---|
| **Ideal-Observer Channel** | `SDO/AIA 193 Å` coronal EUV (`1.5 MK` background corona + `20 MK` flare plasma) over `15.0 min` (`t_peak - 9m` to `+6m`) |
| **Independent Objective GT** | `SOHO/LASCO` white-light coronagraph (`2–30 R_sun`, NASA CDAW CME Catalog), physically disjoint spacecraft at Sun–Earth L1 |
| **Decisive Non-Rigid Cues** | Persistent asymmetric twin/expanding coronal dimming cavities, propagating EUV wave fronts, untwisting/escaping dark filaments vs. intact closed overarching magnetic strapping arcades |
| **Quadrant Margin & Disambiguator** | `±10°` axis safety buffer (`10°–80°`, `100°–170°`, `190°–260°`, `280°–350°`); Solar North=UP, Solar East=LEFT explicitly declared |
| **Empirical Solvability Proof** | Astra conditional quadrant accuracy **`7/7 = 100.0%`** (`p = 6.1e-5`); Opus + Astra complementary union **`11/15 = 73.3%`** |
| **Anti-Shortcut Margin** | All 17 classical, directional-vector, and 25-feature supervised LOO ML baselines score **`0.0%–26.7%` (`< 30%`, `Exact = 0`)** |

## Closed 3-Step Physical Inference Chain (§3.2)
1. **Information source**: Each sequence provides 6 chronological `512 × 512` `SDO/AIA 193 Å` frames (`1.2"/px`, `3.0 min` cadence, `15.0 min` total centered on the actual EUV lightcurve peak) showing the evolving non-rigid magnetic loop topology around a major on-disk active-region flare.
2. **Extraction & derivation**: After normalizing frame exposure and computing base-difference (`I_t - I_0`) and running-difference (`I_t - I_{t-1}`) maps, an ideal observer distinguishes true coronal magnetic breakout—evidenced by expanding open coronal dimming cavities, propagating large-scale EUV wave arcs, or detaching dark filament channels—from confined flares and failed eruptions where heated plasma or rising dark domes arrest cleanly beneath intact closed overarching magnetic strapping loops. For eruptive events, tracing the coherent non-rigid launch direction of the escaping filament, opening loop front, and evacuated dimming channel away from the flare core determines the projected outer-corona CME propagation quadrant (`NE` upper-left, `NW` upper-right, `SE` lower-left, `SW` lower-right).
3. **Uniqueness & physical margin**: Every eruptive case is restricted to non-Halo `SOHO/LASCO` CDAW CMEs (`width = 71°–257°`, `speed = 357–832 km/s`) whose independently measured Central Position Angle lies at least `10°` away from every cardinal axis (`N/E/S/W`), while every `confined` case is verified to have zero CDAW CMEs anywhere in the hemisphere across `[-30 min, +180 min]`, guaranteeing unique, unambiguous ground truth.
