# HANDOFF: HR-diagram generative-model benchmark

You are an LLM assistant continuing a research-engineering project with a human collaborator. Read this whole file first. It contains the goal, decisions, workflow, current state and the next step. Treat it as the source of truth, then verify the repo state with git before acting (section 2).

Last updated: 2026-12-14, end of session 1 (late evening, Cairo time).

## 0. First actions in every session
1. Run the "session start" checklist in section 2 and show the human the output.
2. Read `DECISIONS.md` and the status table in section 9 of this file.
3. Tell the human in 3 lines where we are and what the next step is. Then go.

## 1. How to work with the human (working protocol)
- Work step by step. You write one script or command block. The human runs it on their own machine and pastes the full output (or the error). You review it, fix errors, then give the next step.
- The human runs the code, not you. You cannot see their disk. Never assume a file exists; ask for `Get-ChildItem` or `git status` output when unsure.
- After each completed step: tick the matching deliverables in section 9, give the exact commit command(s) and message, and tell the human what to paste back.
- Give code in fenced blocks with the target file path above it. Prefer full-file replacements over partial edits to avoid copy errors.
- The first collaborator works on Windows with PowerShell, Python 3.10.0. Use PowerShell syntax (`Select-Object -First 20`, not `head`; `Remove-Item`, `Move-Item`). Ask your human which OS they use and adapt.
- Be honest about uncertainty. Mark what you verified versus what you assume. Do not invent column names, table names or numbers; probe or ask.
- Keep replies short and structured. Do not repeat the plan; report results, decisions and the next step.
- Do not write claims that the data cannot support (see "Claims removed" in `DECISIONS.md`).

## 2. Git and collaboration protocol (two humans, two LLM sessions)
Repo: `https://github.com/yuseiff/Generative-Deep-Learning-Approaches-for-Modeling-Stellar-Evolution-Pathways` (public). Working branch: `refactor/benchmark`. Legacy state is tagged `v0-legacy` on `main`.

**Session start (always, before any work):**
```bash
git fetch origin
git status
git checkout refactor/benchmark
git pull --rebase origin refactor/benchmark
git log --oneline -10
```
Read what the other person changed (`git log`, `git diff HEAD~N --stat`) and read the "Session log" at the bottom of this file. If anything conflicts with what you were told, stop and ask the human.

**During the session:**
- Small commits, one per completed step, message format: `Phase N: <what changed>`.
- Before each commit: `git status --short` and check no forbidden file is staged (below).
- Do not rewrite shared history (`push --force`, `rebase` on pushed commits) without explicit human approval.

**Session end (always):**
1. Update the status table (section 9) and append an entry to the Session log (section 13): date, who, what was done, what is next, anything pending.
2. `git add` the changed files, commit, then:
```bash
git pull --rebase origin refactor/benchmark
git push origin refactor/benchmark
```
3. If the rebase conflicts: stop, show the conflicting files to the human, resolve together. Never discard the other person's changes silently.

**Work split:** avoid editing the same file at the same time. Say in the Session log which phase or files each person is taking.

**Never commit:** `Research/` (private manuscript drafts, cover letters, templates), `manuscript_latex.pdf`, raw data (`data/raw`, `data/processed`, the HYG csv folder `Hygv42*/`), model weights or checkpoints (`*.h5 *.pkl *.npy *.pt *.ckpt`), `runs/`, credentials. These are in `.gitignore`. Commits are made by the humans; you give the commands.

## 3. Goal
Turn an earlier GAN-vs-VAE demo on the HYG star catalog into a rigorous benchmark paper: **learning the distribution of stars in HR (color-magnitude) space with deep generative models**, with proper baselines, metrics, astrophysical validation and one downstream use.

Contributions the paper can honestly claim:
1. A controlled, multi-seed comparison of GAN, VAE, diffusion and strong classical baselines (GMM, KDE, normalizing flow) on a volume-limited Gaia sample.
2. A metric suite separating fidelity, diversity and physical plausibility, with a real-vs-real floor.
3. Astrophysical checks (main sequence, giant branch, red clump, white dwarfs vs isochrones).
4. One downstream task showing practical value.

Working title direction: "Benchmarking deep generative models for the color-magnitude distribution of stars" (drop "evolution pathways").

## 4. Why the legacy work is being redone (neutral summary)
The legacy results (in `results_legacy/`, tag `v0-legacy`) came from a first exploratory version and are not used as evidence. Main reasons:
- Selection effects: the HYG catalog is a magnitude-limited compilation (Hipparcos, Yale Bright Star, Gliese), so it is not a population sample.
- Redundant or contaminated features (`absmag`, `lum`, `log_lum` carry the same information; `dist` is not intrinsic).
- No held-out test set; reconstruction error dominated by the distance column; no baselines; no seeds.
- Interpolation in latent space was described as stellar evolution, which the data cannot show.
- GAN checkpoint selection by generator loss (not meaningful for GANs).

## 5. Decisions made (full table in `DECISIONS.md`)
- Primary data: Gaia DR3 (`gaiadr3.gaia_source`), volume-limited. Test/replication: Gaia DR4 (`gaiadr4.gaia_source`), evaluation only.
- Volume limit (decided, option B): main benchmark at **300 pc** (observed parallax > 3.333 mas) = 3,467,051 stars after quality cuts (from a server-side COUNT query). Nested 200 pc (1,322,416) and 100 pc (207,231) subsets for a completeness diagnostic and an optional scaling study. Before cuts the 300 pc volume sample is 5,606,861 rows.
- Download strategy (decided): anonymous ESA TAP is capped at 50,000 rows per query, so use adaptive chunking (section 11).
- Features: `bp_rp` and `M_G = G + 5*log10(parallax_mas) - 10`. Optional independent third feature later.
- Downstream task (proposed): conditional generation of color given M_G.
- Secondary dataset (proposed): HYG v4.2 within a defensible volume.
- Framework: PyTorch. Models: GMM, KDE, normalizing flow (baselines); VAE (beta-VAE), GAN (stable variant), diffusion (MLP denoiser, TabDDPM-style).
- Open: relationship to the existing manuscript, target venue, astrophysics reviewer. Ask the humans; do not assume.

## 6. Environment (first collaborator's machine)
Windows 10/11, PowerShell, Python 3.10.0. numpy 2.2.6, pandas 2.2.3, scipy 1.15.3, scikit-learn 1.7.2, matplotlib 3.10.8, torch 2.14.0 CPU build (no GPU), astroquery 0.4.11 (installed but NOT used for Gaia, see section 8), TensorFlow 2.19 also installed (legacy only; prints harmless protobuf errors if imported). 8 CPU threads. Pins are in `requirements.txt`. Free Colab/Kaggle GPU can be used for hyperparameter sweeps if CPU is too slow; keep the code device-agnostic.

## 7. Repo layout
```
configs/ data/ notebooks/ results/ scripts/ src/ tests/   (new work; some contain only .gitkeep)
configs/data.yaml    dataset config (release, server, d_max_pc 300, cuts, split seed, maxrec 50000, paths)
src/data.py          query builder, download, load_raw, apply_cuts, assign_split, process (download is being rewritten, section 11)
src/gaia_tap.py      minimal Gaia TAP client (use this, not astroquery.gaia); run_async accepts maxrec
src/__init__.py      required (without it another installed package named "src" shadows ours)
scripts/gaia_probe.py, gaia_dr4_columns.py, gaia_count.py, gaia_limits.py (declared TAP limits)
scripts/make_dataset.py (download + process; --max-chunks N test run), plot_hr.py, plot_completeness.py, tick.py (ticks HANDOFF checklist lines, appends session log)
data/query.adql      query template written by make_dataset.py
results/gaia_counts.csv   star counts per distance limit and cut set
results_legacy/      old runs (images/csv only, weights untracked)
notebooks_legacy/    old GAN and VAE notebooks (TensorFlow/Keras)
DECISIONS.md, HANDOFF.md, requirements.txt, LICENSE (MIT, code), .gitignore
```
Scripts add the repo root to `sys.path` themselves and are run from the repo root, e.g. `python scripts/gaia_count.py esa`.

## 8. Gaia access: what we learned (read before touching the archive)
- Use `src/gaia_tap.py` (`run_sync`, `run_async`, `server="esa"` or `"ari"`). `astroquery.gaia` calls the archive at import time and hangs when the archive is in maintenance.
- The ESA archive web server returns HTTP 200 even for its maintenance page, so a 200 status does not mean the service is up. The client raises `TapError` when it receives HTML.
- ESA TAP: `https://gea.esac.esa.int/tap-server/tap` (works as of 2026-12-14 evening; it was down for maintenance earlier that day around the DR4 release on 2026-12-02). ARI Heidelberg mirror `https://gaia.ari.uni-heidelberg.de/tap` returned HTTP 500 on 2026-12-14; unverified fallback.
- HARD LIMITS (read from `/capabilities` on 2026-12-14): anonymous queries return at most **50,000 rows** and 100 MB, execution time 3600 s. `MAXREC` cannot exceed 50,000. Truncation is SILENT (CSV output, HTTP 200, no error), so a result of exactly 50,000 rows means truncated. `src/data.py` raises on this.
- Use async queries for anything that scans `gaia_source` (counts, downloads); sync is fine for `tap_schema` queries and `TOP n`.
- DR4 `gaia_source` (123 columns) has `ruwe`, `parallax`, `parallax_over_error`, `bp_rp`, `phot_g_mean_mag`, `phot_{g,bp,rp}_mean_flux_over_error`, `teff`, `ebpminrp`. No BP/RP excess-factor column was found. DR4 was released on 2026-12-02 and may have errata; treat as provisional.

## 9. Plan, deliverables and status
Legend: [x] done, [~] partial, [ ] pending.

**Phase 0: decisions and cleanup**
- [x] Tag `v0-legacy` (on GitHub), clean `main`, legacy moved
- [x] `.gitignore`, `requirements.txt`, LICENSE
- [~] `DECISIONS.md` (items 9 to 11 open)

**Phase 1: data redesign**
- [x] Gaia client, archive probes, DR3 counts per distance limit (`results/gaia_counts.csv`)
- [x] DR4 column check
- [~] `data/query.adql` and `src/data.py`: query, cuts, features, hash split and scaler are written but UNTESTED end to end; the download must be rewritten as adaptive chunking (section 11)
- [ ] Cut table (rows surviving each cut, cumulative) and split sizes
- [ ] HR density figure from our data
- [ ] `DATA.md` data card
- [ ] DR4 test sample built with equivalent cuts

**Phase 2: evaluation framework first**
- [ ] `src/metrics.py` with unit tests (sliced Wasserstein, MMD, C2ST, precision/recall/density/coverage, test log-likelihood, region coverage)
- [ ] Real-vs-real floor (train vs test) and ceilings (shuffled columns, Gaussian fit): `results/floor_and_ceilings.csv`

**Phase 3: baselines** GMM (BIC), KDE, normalizing flow, 5 seeds, same tuning budget.

**Phase 4: deep models** PyTorch VAE (beta-VAE, latent 2/4/8), stable GAN (WGAN-GP or hinge + spectral norm; choose checkpoints by a sample metric, never generator loss), diffusion (MLP denoiser). Equal tuning budget (e.g. 30 random configs each), 5 seeds, config-driven runner, large batches (512 to 4096).

**Phase 5: astrophysical validation** main-sequence mean relation and width by color bin, giant branch and red clump position, white-dwarf density, isochrone overlay (MIST/PARSEC), fraction of generated stars in empty regions. Optional quantitative latent analysis (classifier on latent code), not colored scatter plots.

**Phase 6: downstream task** conditional generation (color given M_G) with CRPS or interval coverage; alternatives: likelihood outlier detection, rare-class augmentation.

**Phase 7: manuscript** rewrite around the new claims, citation audit (every citation must support its sentence), figures generated by scripts, limitations section, internal review by an astrophysicist and one person reproducing a table.

**Phase 8: release** tagged repo, Zenodo DOI for code and weights, arXiv preprint, submission.

## 10. Experimental protocol and metrics (fixed rules)
- Same split, scaler (fit on train), tuning budget and seeds for all models; 5 seeds, report mean and std.
- Two-sample metrics on fixed random subsamples (50k to 100k) of test vs generated; always report the real-vs-real floor beside every metric.
- Metrics: sliced Wasserstein, MMD (RBF, median heuristic), C2ST accuracy, precision/recall/density/coverage (k-NN), test log-likelihood (flow, GMM, KDE, VAE ELBO; GAN has none), coverage per HR region (main sequence, giants, white dwarfs), physics metrics (section 9, Phase 5), cost (train time, sampling time, parameters).
- DR4 is evaluation only: no tuning, no training on DR4. Report DR3 test and DR4 side by side.

## 11. Next step (Step 1.2b: adaptive downloader)
Current state: `src/data.py` has `chunk_bounds` (16 equal `random_index` ranges over 0 to 2e9), `download` and `load_raw`. The first test run returned exactly 50,000 rows for chunk 0 (expected about 350,000): server cap. The guard in `download` now raises on that, so `python scripts/make_dataset.py` will fail at chunk 0 until the downloader is rewritten. Do NOT run the full script before that. `data/raw/dr3_300pc/chunk_00.csv.gz` (truncated) must be deleted if it exists.

To do: rewrite `download` so that for each range it runs the query; if the result has >= 50,000 rows it splits the range in half and recurses; otherwise it saves the rows. Name files by range (e.g. `chunk_{lo:010d}_{hi:010d}.csv.gz`), write via `.tmp` then rename so it is resumable, print one progress line per job and keep a `--max-jobs N` test flag. Expect roughly 150 to 250 jobs, each minutes at most; consider 3 to 4 parallel jobs only after checking ESA tolerates it. Change `load_raw` so it no longer requires exactly `n_chunks` files: instead check that the saved ranges tile [0, random_index_max) with no gap or overlap, and that no file has 50,000 rows. Then run it, run `process`, and verify that "Check vs COUNT query" prints MATCH for 3,467,051 (counts after cuts). Then `scripts/plot_hr.py`, `scripts/plot_completeness.py`, write `DATA.md`, tick Phase 1 with `scripts/tick.py`, commit.

Original description of Step 1.2 for context:
Write and run the real DR3 download: `data/query.adql` with the cuts in `DECISIONS.md` at the 200 pc limit (select `source_id, parallax, parallax_over_error, phot_g_mean_mag, bp_rp` plus the quality columns needed for the cut table), then `src/data.py`: chunked async download (about 1.3M rows; chunk by `source_id` ranges or `random_index`), save to `data/raw/` (not committed), compute `M_G`, apply the cumulative cut table, hash split by `source_id`, fit the scaler on train, save processed arrays to `data/processed/` (not committed). Print the cut table and split sizes; save the cut table to `results/cut_table.csv` (committed). Then the HR density figure and `DATA.md`.

## 12. Open questions for the humans
1. Relationship of this work to the existing manuscript (revise, replace, or separate). Ask; do not assume.
2. Target venue; who reviews the astrophysics sections.
3. Work split between the two collaborators (phases per person).
4. (Resolved) volume limit is 300 pc, decided 2026-12-14. Changing it means redoing the download.

## 13. Session log (append newest at the bottom)
- 2026-12-14, session 1 (first collaborator + an LLM assistant): Phase 0 done and pushed (`v0-legacy`, skeleton, decisions). Gaia client written; ESA archive probed (DR3 and DR4 reachable in the evening); DR3 counts computed (200 pc, 1,322,416 stars); DR4 columns checked. HANDOFF.md written for the second collaborator. Next: Step 1.2 (section 11). Pending at the end of the session: commit and push of the Gaia client, probes, counts, DECISIONS.md and this file.
- 2026-12-14, session 1, late (first collaborator + LLM): decided 300 pc main benchmark (3,467,051 stars after cuts, DR3) with nested 200/100 pc subsets. Wrote configs/data.yaml, src/data.py, make_dataset/plot_hr/plot_completeness/tick/gaia_limits scripts. First download test hit the anonymous 50,000-row hard cap (silent truncation); added maxrec and truncation guards. Decided adaptive chunking. NOT yet done: adaptive downloader, full download, processing, figures, DATA.md. Next: section 11. Work split with the second collaborator not yet agreed (open question 3).
