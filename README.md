# Benchmarking deep generative models for the color-magnitude distribution of stars

Work in progress. This repository is being rebuilt from an earlier exploratory GAN-vs-VAE study on the HYG star catalog into a controlled benchmark on Gaia data. Nothing here is a final result yet.

## What this project does

The goal is to learn the joint distribution of stars in the Hertzsprung-Russell (color-magnitude) plane, `(bp_rp, M_G)`, with deep generative models, and to compare them fairly against strong classical baselines.

Planned comparison:

| Family | Models |
|--------|--------|
| Classical baselines | Gaussian mixture (BIC-selected), kernel density estimate, normalizing flow |
| Deep generative models | beta-VAE, stable GAN (WGAN-GP or hinge loss with spectral norm), diffusion model (MLP denoiser) |

Planned evaluation:
- Fidelity and diversity metrics: sliced Wasserstein, MMD, classifier two-sample test, precision / recall / density / coverage, test log-likelihood where defined.
- A real-vs-real floor (train vs test) shown beside every metric, plus simple ceilings (shuffled columns, Gaussian fit).
- Astrophysical checks: main-sequence relation and width, giant branch and red clump, white-dwarf region, isochrone overlay.
- One downstream task: conditional generation of color given absolute magnitude.
- 5 seeds and an equal tuning budget for every model.

What the study does not claim: that generative models predict stellar evolution, that latent clusters are evolutionary stages, or that the models learn stellar physics. They learn a density over an observed sample, and the paper will be limited to that.

## Data

- **Main set:** Gaia DR3 (`gaiadr3.gaia_source`), volume-limited at 300 pc by observed parallax, with astrometric and photometric quality cuts. A server-side count gives 3,467,051 stars after cuts. Nested 200 pc and 100 pc subsets are used for a completeness diagnostic.
- **Test / replication set:** Gaia DR4 (`gaiadr4.gaia_source`), evaluation only. No training or tuning on DR4. DR4 re-measures many DR3 stars, so this is a cross-release robustness check, not independent data.
- **Secondary (planned):** HYG v4.2 within a defensible volume, as a link to the earlier work.
- **Features:** `bp_rp` and `M_G = G + 5 log10(parallax_mas) - 10`. Extinction is ignored, which is a stated limitation at 300 pc.
- **Split:** deterministic hash of `source_id` (70 / 15 / 15), scaler fit on the training split only.

Raw and processed data are not stored in the repository. They are downloaded from the ESA Gaia archive by the scripts. Anonymous queries are capped at 50,000 rows each, so the download uses chunked queries (see `HANDOFF.md`, section 11, for the current state).

## Repository layout

```
configs/        dataset and experiment configs (data.yaml)
data/           query template (raw and processed data are git-ignored)
src/            library code: Gaia TAP client, data pipeline (metrics and models to come)
scripts/        runnable scripts: archive probes, dataset build, plots
results/        small committed outputs (cut table, split sizes, counts, figures)
results_legacy/ outputs of the earlier HYG study (kept for transparency, not used as evidence)
notebooks_legacy/ original GAN and VAE notebooks (TensorFlow/Keras)
tests/          unit tests (to come)
DECISIONS.md    decisions, cuts and removed claims
HANDOFF.md      full state of the project, plan, status checklist and session log
```

The earlier work is preserved at the git tag `v0-legacy`.

## Setup

Python 3.10 or newer.

```bash
git clone https://github.com/yuseiff/Generative-Deep-Learning-Approaches-for-Modeling-Stellar-Evolution-Pathways.git
cd Generative-Deep-Learning-Approaches-for-Modeling-Stellar-Evolution-Pathways
git checkout refactor/benchmark
pip install -r requirements.txt
```

Run scripts from the repository root, for example:

```bash
python scripts/gaia_count.py esa      # star counts per distance limit (needs the ESA archive to be up)
python scripts/gaia_limits.py         # declared TAP row and time limits
```

The dataset build (`python scripts/make_dataset.py`) is being rewritten to work around the row cap and should not be run until the status checklist in `HANDOFF.md` marks it done.

Note: `astroquery.gaia` is deliberately not used. It contacts the archive at import time and hangs when the archive is in maintenance, so the repository ships a minimal TAP client in `src/gaia_tap.py`.

## Status

Tracked in `HANDOFF.md` (section 9). Summary as of 2026-12-14:

- [x] Legacy work archived and tagged
- [x] Gaia access, DR3 counts, DR4 column check
- [~] Data pipeline written, download being rewritten (adaptive chunking)
- [ ] Metrics and baselines
- [ ] Deep models (VAE, GAN, diffusion)
- [ ] Astrophysical validation and downstream task
- [ ] Manuscript

## Collaboration

Two collaborators work on the branch `refactor/benchmark`. Pull with rebase at the start of every session and push at the end. Rules and the session log are in `HANDOFF.md`.

## License and data

Code is released under the MIT license (see `LICENSE`). Gaia data are provided by ESA/Gaia/DPAC under the terms of the Gaia archive; please acknowledge Gaia (https://www.cosmos.esa.int/gaia) when using results derived from it.

## Citation

No paper is available yet. A citation entry will be added when the preprint is released.
