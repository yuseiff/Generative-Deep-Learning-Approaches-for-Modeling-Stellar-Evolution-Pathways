import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.gaia_tap import run_sync


def show(title, fn):
    print(f"\n== {title}")
    try:
        print(fn().to_string(index=False, max_rows=60))
    except Exception as e:
        print("FAILED:", repr(e)[:300])


for server in ("esa", "ari"):
    print(f"\n########## server: {server}")
    show("DR3 trivial query", lambda: run_sync(
        "SELECT TOP 3 source_id, parallax, phot_g_mean_mag FROM gaiadr3.gaia_source", server))
    show("Gaia source tables available", lambda: run_sync(
        "SELECT table_name FROM tap_schema.tables WHERE table_name LIKE 'gaiadr%.gaia_source%'", server))
    show("DR4 gaia_source columns of interest", lambda: run_sync(
        "SELECT table_name, column_name FROM tap_schema.columns "
        "WHERE table_name LIKE '%dr4%gaia_source' AND ("
        "column_name LIKE '%parallax%' OR column_name LIKE '%ruwe%' "
        "OR column_name LIKE '%bp_rp%' OR column_name LIKE '%phot_g_mean%' "
        "OR column_name LIKE '%excess%' OR column_name = 'source_id')", server))