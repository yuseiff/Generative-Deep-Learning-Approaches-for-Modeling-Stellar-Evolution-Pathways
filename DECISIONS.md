# Project decisions

Last updated: 2026-12-14

| # | Decision | Status | Choice |
|---|----------|--------|--------|
| 1 | Primary dataset | proposed | Gaia DR3, volume-limited, parallax_over_error > 10 |
| 2 | Secondary dataset | proposed | HYG v4.2 with a volume cut (robustness check) |
| 3 | Core features | proposed | bp_rp, M_G (independent features only; no lum, log_lum, dist) |
| 4 | Downstream task | proposed | Conditional generation / color imputation |
| 5 | Framework | proposed | PyTorch |
| 6 | Existing Springer Nature submission | OPEN | Revise or withdraw and resubmit (to decide) |
| 7 | Target venue | OPEN | Applied ML-for-astronomy journal, workshop as checkpoint |
| 8 | Reviewer for astrophysics sections | OPEN | To decide |

## Claims removed from the legacy work
- "Predicts stellar evolution" / "future states of stars"
- "Latent clusters correspond to evolutionary stages"
- "GAN/VAE learn physics"

## Why
See the publication plan. Legacy results are kept in `results_legacy/` and tagged `v0-legacy`; they are not used in the new paper.
