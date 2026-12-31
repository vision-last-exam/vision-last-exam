# Blind Frontier Self-Evaluation & Reference Verification (`phys-saturn-ringshadow-001`)

This file records the exact, strictly separated outcomes of (1) the Harbor container infrastructure checks (`oracle` / `nop`), (2) the independent zero-GT 3D physics solvability oracle (`authoring/blind_physics_oracle.py`), (3) non-physics classical CV & adversarial baselines, and (4) the airgapped frontier model self-evaluation (`GPT-6.3 Astra`, `xhigh` reasoning effort).

## Summary Comparison Table

| Evaluation | Agent / Method | Harness & Environment | Airgapped (`web_search`) | Outcome / Reward | Accuracy / Diagnostics |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Harbor Oracle** | `solution/solve.sh` | Harbor Docker (`python:3.12-slim`) | N/A | **`reward = 1.0`** | `12/12` exact, $\tau = +1.0000$, `0` exceptions (`14s`) |
| **Harbor Nop** | `nop` | Harbor Docker (`python:3.12-slim`) | N/A | **`reward = 0.0`** | `valid_submission = false` (`missing_answer_file`, `12s`) |
| **Blind 3D Physics Oracle** | `authoring/blind_physics_oracle.py` (reads ONLY `obs_01..12.png` + universal Saturn/ISS WAC constants; zero GT/ephemeris) | Local Python (`numpy`/`scipy`/`cv2`) | Offline (`0`) | **`reward = 1.0`** | `12/12` exact, $\tau = +1.0000$, $\rho = +1.0000$, MAE $= 0.55^\circ$ vs `>= 1.532°` min gap |
| **Classical CV / ML Baselines** | `authoring/classical_cv_baselines.py` (`29` attacks) + Pre-Astra blind-review adversarial suite (`56` attacks, incl. filesystem side-channels) | Local Python | Offline (`0`) | **`reward = 0.0` (`0/85`)** | Authoring max `3/12` (`max |tau| = 0.4545`); blind-review max `5/12` |
| **Airgapped Frontier Self-Eval** | **GPT-6.3 Astra** (`reasoning_effort = xhigh`) | Harbor (`codex` agent, Docker `python:3.12-slim`, code execution enabled, `authoring/` stripped) | Yes (`0` web searches) | **`reward = 0.0`** | `AgentTimeoutError` at `5400.0s`, `valid_submission = false` (`missing_answer_file`); `91` bash/Python cmds, `175` reasoning blocks; top-ranked intermediate ordering at cmd `#86`: `0/12` exact ($\tau = +0.1515$, `28` inversions; across all 20 printed candidates: max `4/12` exact, max $\tau = +0.2424$) |

## Airgapped Frontier Run Forensics (`GPT-6.3 Astra xhigh`)

Exact machine-readable summary is archived at `authoring/astra_xhigh/run_summary.json`.

- **Execution Setup:** Clean Harbor Docker trial (`cpus = 2`, `memory_mb = 3072`, `timeout_sec = 5400`) built from a scratch copy with `authoring/` excluded and full scientific Python stack (`numpy`, `scipy`, `pillow`, `opencv-python-headless`, `scikit-image`) preinstalled. Web search was explicitly disabled (`web_search_calls = 0`), with zero fatal API or harness errors (1 transient stream reconnect auto-recovered immediately) throughout the full 90-minute budget (`16:16:16Z`–`17:46:16Z`, `14.67M` input tokens, `83,913` output tokens).
- **Observed Strategy & Failure Analysis:**
  1. Astra executed `91` bash/Python commands, `175` reasoning blocks, and inspected `43` generated crop/overlay diagnostic images—confirming full engagement with the visual physics rather than harness or format friction.
  2. Astra built custom 3D oblate-spheroid photometric and limb-fitting scripts (`fit_oblate_acc.py`, `fit_qsign.py`), attempted to solve the 3D solar vector from globe shading plus ring geometry, and applied the `> 1.5°` minimum gap constraint across candidate branches.
  3. **Core Bottleneck:** Fitting Lambertian/photometric globe shading without jointly ray-tracing the sharp multi-band ring shadow boundaries (C/B/Cassini/A) and Saturn's oblate shadow cut across the sunlit rings left a severe two-branch ambiguity in viewing inclination sign (`q = ±1`, sunlit vs unlit ring face / north-vs-south hemisphere flip). At command `#86` (shortly before timeout), Astra's `#1` top-ranked intermediate ordering candidate scored **`0/12` exact matches** ($\tau = +0.1515$, $\rho = +0.2028$, `28` pairwise inversions), and across all 20 printed branch candidates the oracle-best reached at most `4/12` exact ($\tau = +0.1515$) and max $\tau = +0.2424$ (`3/12` exact, `25` inversions). Astra continued writing angular ring-profile scripts through command `#91` trying to resolve the high-inclination branch ambiguity until hitting `AgentTimeoutError` at `5400.0s` without writing `/workspace/answer.json` (`reward = 0.0`).
- **Interpretation:** Combined with the `12/12` (`MAE = 0.55°`, $\tau = +1.0000$) recovery of the independent blind 3D ray-tracing physics oracle and the `0/85` failure of non-physics classical CV/ML/adversarial attacks, this confirms both unambiguous physical solvability and genuine `III. Super-Decoding` difficulty for current code-enabled frontier multimodal agents.
