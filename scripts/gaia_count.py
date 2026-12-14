import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.gaia_tap import run_async
SERVER = sys.argv[1] if len(sys.argv) > 1 else "esa"

# Quality cuts following the Gaia Collaboration (2018) HR diagram selection,
# adapted to DR3 (RUWE instead of the DR2 chi2 cut).
QUALITY = """
  AND ruwe < 1.4
  AND phot_g_mean_flux_over_error > 50
  AND phot_bp_mean_flux_over_error > 20
  AND phot_rp_mean_flux_over_error > 20
  AND phot_bp_rp_excess_factor > 1.0 + 0.015 * POWER(bp_rp, 2)
  AND phot_bp_rp_excess_factor < 1.3 + 0.06 * POWER(bp_rp, 2)
"""


def query(dmax_pc, quality=True):
    q = f"""
    SELECT COUNT(*) AS n
    FROM gaiadr3.gaia_source
    WHERE parallax_over_error > 10
      AND parallax > {1000.0 / dmax_pc}
      AND bp_rp IS NOT NULL
      AND phot_g_mean_mag IS NOT NULL
    """
    if quality:
        q += QUALITY
    return q


rows = []
for dmax in (100, 200, 300, 500):
    for quality in (False, True):
        n = int(run_async(query(dmax, quality), server=SERVER).iloc[0, 0])
        rows.append({"d_max_pc": dmax, "quality_cuts": quality, "n_stars": n})
        print(f"d < {dmax:>3} pc | quality={quality!s:5} | {n:,}", flush=True)

Path("results").mkdir(exist_ok=True)
with open("results/gaia_counts.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["d_max_pc", "quality_cuts", "n_stars"])
    w.writeheader()
    w.writerows(rows)
print("saved results/gaia_counts.csv")