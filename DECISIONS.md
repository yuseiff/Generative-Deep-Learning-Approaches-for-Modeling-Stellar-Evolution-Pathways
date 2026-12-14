# Project decisions

Last updated: 2026-12-14 (end of session 1)

| # | Decision | Status | Choice |
|---|----------|--------|--------|
| 1 | Primary dataset | decided | Gaia DR3 (`gaiadr3.gaia_source`, ESA TAP), volume-limited |
| 2 | Test / replication set | decided | Gaia DR4 (`gaiadr4.gaia_source`), same volume limit and equivalent cuts, evaluation only (no tuning, no training) |
| 3 | Volume limit | decided | Main benchmark at 300 pc (observed parallax > 3.333 mas): 3,467,051 stars after quality cuts (COUNT query; the download must reproduce this number). Nested 200 pc (1,322,416) and 100 pc (207,231) subsets for a completeness diagnostic and an optional scaling study. Chosen for more stars and rarer populations (WDs, giants, subdwarfs); the cost is lower faint-end completeness, which we measure and report (`scripts/plot_completeness.py`) |
| 4 | Secondary dataset | proposed | HYG v4.2 restricted to a defensible volume (robustness check, link to earlier work) |
| 5 | Core features | proposed | `bp_rp` and `M_G = G + 5*log10(parallax_mas) - 10`. No `lum`, `log_lum`, `dist`. Extinction ignored within 300 pc (state in paper as a limitation). Optional independent third feature later |
| 6 | Downstream task | proposed | Conditional generation: color given M_G (imputation) |
| 7 | Framework | decided | PyTorch (current machine is CPU-only; GPU via Colab or Kaggle only if needed for sweeps) |
| 8 | Git workflow | decided | Single branch `refactor/benchmark`; pull with rebase at session start; push at session end; humans make the commits |
| 9 | Relationship to the existing manuscript | OPEN | To decide |
| 10 | Target venue | OPEN | Applied ML-for-astronomy journal, workshop as checkpoint |
| 11 | Reviewer for the astrophysics sections | OPEN | To decide |
| 12 | Download strategy | decided | Anonymous ESA TAP has a hard cap of 50,000 rows per query (checked in `/capabilities`; `MAXREC` cannot raise it). Use adaptive chunking: split the `random_index` range recursively and halve any chunk that returns 50,000 rows. An ESA account login is the alternative (credentials must never enter the repo) |

## DR3 quality cuts (decided)
- `parallax_over_error > 10`, `parallax > 3.333` (mas, i.e. 300 pc), `ruwe < 1.4`
- `phot_g_mean_flux_over_error > 50`, `phot_bp_mean_flux_over_error > 20`, `phot_rp_mean_flux_over_error > 20`
- `1.0 + 0.015*bp_rp^2 < phot_bp_rp_excess_factor < 1.3 + 0.06*bp_rp^2`
- `bp_rp` and `phot_g_mean_mag` not null

## DR4 test-set cuts
Same as DR3 except the excess-factor cut: no BP/RP excess-factor column was found in `gaiadr4.gaia_source` (checked with `scripts/gaia_dr4_columns.py`). DR4 has `ruwe`, `parallax_over_error`, and the G, BP and RP flux S/N columns. State this difference in the paper. DR4 re-measures many of the same stars, so it is a robustness check across releases, not independent data.

## Claims removed from the legacy work
- "Predicts stellar evolution" / "future states of stars"
- "Latent clusters correspond to evolutionary stages"
- "GAN/VAE learn physics"

## Why
See `HANDOFF.md`. Legacy results are kept in `results_legacy/` and tagged `v0-legacy`; they are not used in the new paper.
