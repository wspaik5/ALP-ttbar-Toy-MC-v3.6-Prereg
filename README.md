# ALP-ttbar Toy MC v3.6 — Pre-Registration

**Loss-Budget Scan of the Two-Stage Discriminator and Location of the Signal Removed by Stage 1**

- DOI: [10.5281/zenodo.24958008](https://doi.org/10.5281/zenodo.24958008)
- Predecessor: v3.5 post-registration, [10.5281/zenodo.24917540](https://doi.org/10.5281/zenodo.24917540)
- Date: 2026-12-08
- Author: W. S. Paik (Independent Researcher, Auckland, New Zealand)

A toy Monte Carlo study (displaced ALP → e⁺e⁻ in tt̄), not a detector simulation.

## Why v3.6

v3.5 found (verdict NOT SUPPORTED) that a λ_pos pre-selection keeping ε* = 0.95 of the signal sends only 2.9% of the conversion candidates to the full fit but raises the toy UL proxy by 1.35%, above the registered 1% tolerance; at ε* = 0.99 the cost was about 0.002% while 66% of the candidates still needed the fit. v3.6 measures the budgets in between and where the lost signal lies.

- **Loss-budget scan:** ε* (target signal kept by stage 1; loss budget 1 − ε*) ∈ {0.99, 0.98, 0.97, 0.95, 0.90}, the v3.5 two-stage code path imported unchanged.
- **Lost signal:** signal selected by the full-tag optimum whose λ_pos lies below the stage-1 threshold; its fraction ℓ(ε*) and the pooled share whose true vertex lies inside a material band.
- **New seeds:** i = 100–149 (not used in v3.0–v3.5). Arms T, M, M0; x ∈ {0, 25, 50, 100, 200, 400}; v3.4 grid.

## No pilot

The registered seeds 100–149 have not been run. The only pre-freeze run of the full v3.6 code path is the seed-0 smoke test (PASS/FAIL only). Predictions rest on the published v3.5 per-seed results (seeds 50–99) and on an analytic calculation with the frozen tag formula that generates no toy sample (`analytic_expectations_v36.py`).

## Gates and predictions

ρ = UL_2s/UL_full. Arm M, x = 0, means over seeds 100–149 unless stated.

| ID | Tier | Criterion |
|---|---|---|
| G0 | Gate | On seeds 50–99, reproduces the published v3.5 rows (full tag, λ_pos, two-stage at 0.99/0.95/0.90): relative 1e-9, thresholds identical |
| G1 | Gate | ε1 ≥ ε*; f_fit non-increasing as ε* falls; window-tracking scan equals the published scan; 0 ≤ ℓ ≤ 1; UL_2s ≤ UL_full/(1 − ℓ) on rows with ℓ < 1 |
| G2 | Gate | ≤ 5% of seeds (≤ 2 of 50) with the two-stage optimum at λ = 100 and B > 0, for every arm, x and ε* |
| C1 | Core | ρ(0.98) < 1.005 |
| C2 | Core | f_fit(0.98) < 0.50 |
| C3 | Core | ρ(0.97) < 1.01 |
| C4 | Core | f_fit(0.97) < 0.30 |
| S1 | Secondary | ρ(0.95) > 1.01 (v3.5 C3 refutation replicates) |
| S2 | Secondary | f_fit(0.95) < 0.25 (v3.5 C2 result replicates) |
| S3 | Secondary | ρ(0.98) < ρ(0.97) < ρ(0.95) |
| S4 | Secondary | pooled in-band share of lost signal > 0.5 at ε* = 0.95 |
| S5 | Secondary | pooled in-band share of lost signal > 0.5 at ε* = 0.97 |
| D1 | Diagnostic | ρ(0.95, x = 400) < ρ(0.95, x = 0) |
| D2 | Diagnostic | ρ(0.99) < 1.001 |

A value equal to a margin counts as REFUTED. Overall verdict, in order:

- NOT EVALUATED if G0 or G1 fails.
- INDETERMINATE if G2 fails, or if any of C1–C4 is not evaluable.
- SUPPORTED if C1–C4 are all confirmed.
- NOT SUPPORTED if C1 and C3 are both refuted.
- PARTIAL otherwise.

## Pre-freeze checks

- **G0 (closure mode, seeds 50–99):** 900 rows, 0 mismatches. Only published v3.5 quantities computed; seeds 100–149 not touched.
- **Smoke test (unregistered seed 0):** PASS. Runs the full code path; only PASS/FAIL printed, no value written, read or used.
- **Decision-logic tests:** 49/49 passed.

## Files

| File | Content |
|---|---|
| `ALP-ttbar_Toy-MC_v3.6_Pre-Registration_..._2026-12-08.pdf` | Pre-registration document |
| `run_v36_prereg.py` | Registered runner (`--closure`, `--smoke`, full run) |
| `analytic_expectations_v36.py`, `.json`, `_output.txt` | Analytic expectation (no toy sample) |
| `logic_tests_v36.py`, `logic_tests_v36_output.txt` | Decision-logic tests |
| `v36_prefreeze_closure.json`, `closure_run.log`, `smoke_run.log` | Pre-freeze G0 run and smoke test |
| `generate_v36_prereg.py` | PDF generator |
| `run_v35_prereg.py`, `v35_prereg_per_seed.csv`, `analytic_expectations_v35.py`, `.json` | Published v3.5 runner, results and analytic calculation (unchanged, MD5-verified) |
| `run_v34_prereg.py`, `run_v33_prereg.py`, `fitterm_v33.py`, `run_v32_prereg.py`, `pileup_v32.py`, `v34_prereg_per_seed.csv`, `v32_prereg_per_seed.csv` | Unchanged earlier modules and reference data |
| `frozen/` | `endcap_sim.py`, `mtag_v24.py`, `mtag_v22.py` (unchanged since v3.0) |

## Reproduce

```
pip install numpy scipy matplotlib reportlab
python run_v36_prereg.py --closure   # gate G0 only
python run_v36_prereg.py             # registered run (after publication; about 16 min on 2 cores)
```

## MD5

```
895a95d97171ca22901b1b0e47508a7b  run_v36_prereg.py
a748663ac862f0180b2de29888a7e784  run_v35_prereg.py
6159dffd3e3e4651a17d98203c2bbb6f  v35_prereg_per_seed.csv
7daa81b2723a1c13df68ee69b428c2d0  frozen/endcap_sim.py
39451a2189d71ec4a9d5990eacb54c6e  frozen/mtag_v24.py
a687701efe4476a999e27b32341c8c39  frozen/mtag_v22.py
51e2c30b8e1def3406c2d1864024d42a  run_v34_prereg.py
67444f7365bf1d6f2375a4cae515c9a1  run_v33_prereg.py
c80d86b3a01469ac8c8edd3104b2f4f2  fitterm_v33.py
c6b7c539ffcaa6fa348953913330dfe4  run_v32_prereg.py
86c676c5600ce758d711be87b880bb4a  pileup_v32.py
bde41591685eeb83ae2201b8327fd635  v34_prereg_per_seed.csv
79950becaef018b35be41a5cea174c26  v32_prereg_per_seed.csv
```

PDF SHA-256: `23e38a89ad68f2ee4501f499c87d881887ec677baba6d41bd7d32acf54dc4c01`

## License

Text and figures: CC BY 4.0. Code: MIT.
