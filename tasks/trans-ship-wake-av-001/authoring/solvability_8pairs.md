# §3.1 Hydrodynamic & Marine Propulsion Solvability (`trans-ship-wake-av-001`)

All 8 clips depict **horizontal water-surface vessel cruising** (`elev ~ 0 deg`, eliminating overhead Lloyd's Mirror `tau(t)` sweeps and exposed rigid-body wheel/blade clocks), yet each pair presents distinct Froude-number bow-wave, aerated wake, and marine propulsion acoustics (`D06` mobile watercraft, disjoint from `D05` static waterfalls).

| GT Pair | Metrics (`60-9.2kHz`) | Discriminative Hydrodynamic & Propulsion Physics |
|---|---|---|
| `video_01 -> audio_05` | `fc=426Hz`, `estd=0.71dB`, `sfm=0.015` | Canal towboat `IRIS-2` pushing steel barges: low-Froude displacement wash + deep `75.6 Hz` diesel rumble |
| `video_02 -> audio_06` | `fc=677Hz`, `estd=0.70dB`, `sfm=0.050` | Gotland fast ferry deck-side open-sea wake: continuous close-range hull-waterline whitewater turbulence |
| `video_03 -> audio_07` | `fc=770Hz`, `estd=0.66dB`, `sfm=0.064` | Heavy-lift cargo ship `HAPPY ROVER` passing breakwater: deep-draft steady hull displacement wake |
| `video_04 -> audio_01` | `fc=717Hz`, `estd=0.90dB`, `sfm=0.065` | Car ferry `Kreuzlingen` steady harbor departure: cycloidal propulsion (`50/150 Hz`) + emerging wake wash |
| `video_05 -> audio_04` | `fc=380Hz`, `estd=1.01dB`, `sfm=0.018` | Twin-hull river fast ferry: steady `25.2 Hz` marine diesel harmonic comb + smooth river wake |
| `video_06 -> audio_08` | `fc=1024Hz`, `estd=0.87dB`, `sfm=0.119` | Passenger liner `NORWEGIAN SUN` bulbous bow: large-hull broadband spilling bow wave |
| `video_07 -> audio_02` | `fc=1487Hz`, `estd=2.50dB`, `sfm=0.286` | Planing outboard motorboat on choppy ocean: high-Froude thin-sheet bow spray hiss + `100/200 Hz` outboard hum |
| `video_08 -> audio_03` | `fc=990Hz`, `estd=0.92dB`, `sfm=0.090` | Hong Kong high-speed `Foilcat` catamaran/hydrofoil: waterjet `1.4/2.8 kHz` whine + foamy stern wake |

## Physical Solvability Proof
- **Froude-number spectral tilt**: Planing spray (`video_07 -> audio_02`, `fc=1487 Hz`) and Foilcat waterjet foam (`video_08 -> audio_03`, `fc=990 Hz`) sustain multi-kHz aerated hiss, whereas heavy barge displacement (`video_01 -> audio_05`, `fc=426 Hz`) and river diesel (`video_05 -> audio_04`, `fc=380 Hz`) concentrate below `500 Hz`.
- **Empirical confirmation**: Opus 5.6 (`3/8`) and GPT-6.3 Astra (`3/8`) independently solved **5/8 distinct pairs** (`V1, V4, V5, V7, V8`) purely from these physical cues while both staying at `EM = 0`.
