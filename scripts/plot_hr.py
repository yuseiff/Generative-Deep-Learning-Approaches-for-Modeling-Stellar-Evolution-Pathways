import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LogNorm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import data

cfg = data.load_config()
d = np.load(Path(cfg["paths"]["processed"]) / "train.npz")
print("bp_rp quantiles (1,50,99%):", np.percentile(d["bp_rp"], [1, 50, 99]).round(2))
print("M_G quantiles (1,50,99%):", np.percentile(d["M_G"], [1, 50, 99]).round(2))

fig, ax = plt.subplots(figsize=(6, 7), dpi=200)
h = ax.hist2d(d["bp_rp"], d["M_G"], bins=[400, 500],
              range=[[-0.6, 4.0], [-5, 17]], norm=LogNorm(), cmap="viridis", cmin=1)
ax.invert_yaxis()
ax.set_xlabel("BP - RP (mag)")
ax.set_ylabel("M_G (mag)")
ax.set_title(f"Gaia DR3, d < {cfg['d_max_pc']} pc, train split (N = {len(d['bp_rp']):,})")
fig.colorbar(h[3], ax=ax, label="stars per bin")
out = Path("results/figures")
out.mkdir(parents=True, exist_ok=True)
fig.savefig(out / "hr_density_dr3_train.png", bbox_inches="tight")
print("saved", out / "hr_density_dr3_train.png")