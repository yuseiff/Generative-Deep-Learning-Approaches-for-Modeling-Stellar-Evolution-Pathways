import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.gaia_tap import run_sync

df = run_sync(
    "SELECT column_name FROM tap_schema.columns "
    "WHERE table_name = 'gaiadr4.gaia_source' AND ("
    "column_name LIKE '%bp%' OR column_name LIKE '%rp%' OR column_name LIKE '%excess%' "
    "OR column_name LIKE '%flag%' OR column_name LIKE '%quality%' OR column_name LIKE '%teff%' "
    "OR column_name LIKE '%ebpminrp%' OR column_name LIKE '%ag_%')"
)
print(len(df), "matching columns")
print(df.to_string(index=False, max_rows=80))
total = run_sync("SELECT COUNT(*) AS n_columns FROM tap_schema.columns WHERE table_name = 'gaiadr4.gaia_source'")
print("\nTotal columns in gaiadr4.gaia_source:", int(total.iloc[0, 0]))