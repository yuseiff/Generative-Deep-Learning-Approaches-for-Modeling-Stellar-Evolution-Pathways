import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import data

cfg = data.load_config()
d = np.load(Path(cfg["paths"]["processed"]) / "train.npz")   # train split only
plx, M = d["parallax"], d["M_G"]

edges = np.arange(-2.0, 16.5, 0.5)
centers = 0.5 * (edges[:-1] + edges[1:])


def counts(mask):
    return np.histogram(M[mask], bins=edges)[0].astype(float)


n100, n200, n300 = counts(plx > 10), counts(plx > 5), counts(plx > 1000.0 / 300)
ok = n100 >= 30
r200 = np.where(ok, n200 / np.maximum(n100, 1), np.nan)
r300 = np.where(ok, n300 / np.maximum(n100, 1), np.nan)

plateau = np.nanmedian(r300[(centers >= 4) & (centers <= 8)])
limit = None
for c, r in zip(centers, r300):
    if c < 4:
        continue
    if np.isnan(r) or r < 0.5 * plateau:
        break
    limit = c

pd.DataFrame({"M_G_center": centers, "n_100pc": n100, "n_200pc": n200, "n_300pc": n300,
              "ratio_200_over_100": r200, "ratio_300_over_100": r300}
             ).to_csv("results/completeness.csv", index=False)

fig, ax = plt.subplots(figsize=(7, 4.5), dpi=200)
ax.plot(centers, r200, "o-", ms=3, label="N(<200 pc) / N(<100 pc)")
ax.plot(centers, r300, "s-", ms=3, label="N(<300 pc) / N(<100 pc)")
ax.axhline(8, ls="--", c="C0", alpha=0.5)
ax.axhline(27, ls="--", c="C1", alpha=0.5)
ax.set_yscale("log")
ax.set_xlabel("M_G (mag)")
ax.set_ylabel("count ratio (dashed: uniform-density expectation 8 and 27)")
if limit is not None:
    ax.axvline(limit, c="k", ls=":", label=f"300 pc completeness limit ~ M_G {limit:.1f}")
ax.legend()
out = Path("results/figures")
out.mkdir(parents=True, exist_ok=True)
fig.savefig(out / "completeness_ratio.png", bbox_inches="tight")

print(f"plateau of N300/N100 for M_G in [4, 8]: {plateau:.1f} (uniform-density expectation: 27)")
print(f"approximate 300 pc completeness limit (ratio falls below 50% of plateau): M_G ~ {limit}")
print(pd.DataFrame({"M_G": centers, "n100": n100, "r200": r200.round(1), "r300": r300.round(1)}
                   ).dropna().iloc[::2].to_string(index=False))