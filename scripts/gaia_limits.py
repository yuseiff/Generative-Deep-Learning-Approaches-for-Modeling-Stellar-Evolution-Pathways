import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import data
from src.gaia_tap import SERVERS, run_async

cap = requests.get(SERVERS["esa"] + "/capabilities", timeout=60).text
found = re.findall(r"<(?:default|hard)[^>]*>\s*\d+\s*</(?:default|hard)>", cap)
print("Declared limits:", found if found else "none found; first 400 chars:\n" + cap[:400])

cfg = data.load_config()
lo, hi = data.chunk_bounds(cfg)[0]
print(f"\nTest: chunk 0 with MAXREC=400000 (expect about {5606861 // cfg['n_chunks']:,} rows) ...", flush=True)
df = run_async(data.build_query(cfg, lo, hi), server=cfg["server"], maxrec=400000)
print("rows returned:", len(df))