import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import data

ap = argparse.ArgumentParser()
ap.add_argument("--config", default="configs/data.yaml")
ap.add_argument("--max-chunks", type=int, default=None,
                help="test run: download only the first N chunks, then stop")
ap.add_argument("--skip-download", action="store_true")
args = ap.parse_args()

cfg = data.load_config(args.config)
data.write_query_template(cfg)
if not args.skip_download:
    data.download(cfg, args.max_chunks)
if args.max_chunks:
    print("Test run finished; skipping processing.")
else:
    data.process(cfg)