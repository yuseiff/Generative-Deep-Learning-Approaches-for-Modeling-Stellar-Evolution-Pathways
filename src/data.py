"""Gaia DR3 dataset builder: chunked download, cuts, features, hash split."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src.gaia_tap import run_async

COLUMNS = [
    "source_id", "parallax", "parallax_error", "parallax_over_error",
    "phot_g_mean_mag", "bp_rp", "ruwe",
    "phot_g_mean_flux_over_error", "phot_bp_mean_flux_over_error",
    "phot_rp_mean_flux_over_error", "phot_bp_rp_excess_factor",
]


def load_config(path="configs/data.yaml"):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def chunk_bounds(cfg):
    n = cfg["n_chunks"]
    edges = np.linspace(0, cfg["random_index_max"], n + 1).astype(np.int64)
    return [(int(edges[i]), int(edges[i + 1])) for i in range(n)]


def build_query(cfg, lo, hi):
    plx_min = 1000.0 / cfg["d_max_pc"]
    cols = ",\n       ".join(COLUMNS)
    return (
        f"SELECT {cols}\n"
        f"FROM gaiadr3.gaia_source\n"
        f"WHERE parallax_over_error > {cfg['parallax_over_error_min']}\n"
        f"  AND parallax > {plx_min}\n"
        f"  AND bp_rp IS NOT NULL\n"
        f"  AND phot_g_mean_mag IS NOT NULL\n"
        f"  AND random_index >= {lo} AND random_index < {hi}"
    )


def write_query_template(cfg, path="data/query.adql"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    text = "-- Volume sample; quality cuts are applied afterwards in src/data.py\n"
    text += "-- Run once per chunk with <LO>, <HI> from chunk_bounds(cfg)\n"
    text += build_query(cfg, "<LO>", "<HI>") + "\n"
    Path(path).write_text(text, encoding="utf-8")
    print("wrote", path)


def download(cfg, max_chunks=None):
    raw = Path(cfg["paths"]["raw"])
    raw.mkdir(parents=True, exist_ok=True)
    bounds = chunk_bounds(cfg)
    if max_chunks:
        bounds = bounds[:max_chunks]
    for k, (lo, hi) in enumerate(bounds):
        out = raw / f"chunk_{k:02d}.csv.gz"
        if out.exists():
            print(f"chunk {k}: exists, skipping", flush=True)
            continue
        print(f"chunk {k}: querying random_index [{lo}, {hi}) ...", flush=True)
        df = run_async(build_query(cfg, lo, hi), server=cfg["server"], maxrec=cfg.get("maxrec"))
        if cfg.get("maxrec") and len(df) >= cfg["maxrec"]:
            raise RuntimeError(f"chunk {k} hit the row cap ({len(df):,}); use more chunks")
        if len(df) in (50000, 100000):
            raise RuntimeError(f"chunk {k} returned exactly {len(df):,} rows: likely truncated by the server")
        tmp = raw / (out.name + ".tmp")
        df.to_csv(tmp, index=False, compression="gzip")
        tmp.replace(out)
        print(f"chunk {k}: {len(df):,} rows saved", flush=True)


def load_raw(cfg):
    files = sorted(Path(cfg["paths"]["raw"]).glob("chunk_*.csv.gz"))
    if len(files) != cfg["n_chunks"]:
        raise RuntimeError(f"Found {len(files)} chunks, expected {cfg['n_chunks']}")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    return df.drop_duplicates("source_id").reset_index(drop=True)


def apply_cuts(df, cfg):
    rows = [(f"Volume sample: parallax_over_error>10, parallax>{1000.0 / cfg['d_max_pc']:.2f} mas, bp_rp and G present", len(df))]

    def step(name, mask):
        nonlocal df
        df = df[mask(df)]
        rows.append((name, len(df)))

    step(f"ruwe < {cfg['ruwe_max']}", lambda d: d["ruwe"] < cfg["ruwe_max"])
    step(f"G flux S/N > {cfg['g_snr_min']}",
         lambda d: d["phot_g_mean_flux_over_error"] > cfg["g_snr_min"])
    step(f"BP and RP flux S/N > {cfg['bp_snr_min']}, {cfg['rp_snr_min']}",
         lambda d: (d["phot_bp_mean_flux_over_error"] > cfg["bp_snr_min"])
         & (d["phot_rp_mean_flux_over_error"] > cfg["rp_snr_min"]))
    step("BP/RP excess factor within bounds",
         lambda d: (d["phot_bp_rp_excess_factor"] > 1.0 + 0.015 * d["bp_rp"] ** 2)
         & (d["phot_bp_rp_excess_factor"] < 1.3 + 0.06 * d["bp_rp"] ** 2))
    df = df.copy()
    df["M_G"] = df["phot_g_mean_mag"] + 5.0 * np.log10(df["parallax"]) - 10.0
    step("Finite features (bp_rp, M_G)",
         lambda d: np.isfinite(d["M_G"]) & np.isfinite(d["bp_rp"]))
    table = pd.DataFrame(rows, columns=["step", "n_remaining"])
    table["n_removed"] = (-table["n_remaining"].diff()).fillna(0).astype(int)
    table["fraction_of_volume_sample"] = table["n_remaining"] / table["n_remaining"].iloc[0]
    return df, table


def assign_split(source_id, cfg):
    s = cfg["split"]
    h = source_id.to_numpy().astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
    h ^= np.uint64(s["seed"])
    h ^= h >> np.uint64(29)
    h *= np.uint64(0xBF58476D1CE4E5B9)
    u = (h >> np.uint64(11)).astype(np.float64) / float(2 ** 53)
    return np.where(u < s["train"], "train",
                    np.where(u < s["train"] + s["val"], "val", "test"))


def process(cfg):
    df = load_raw(cfg)
    df, table = apply_cuts(df, cfg)
    print(table.to_string(index=False))
    Path("results").mkdir(exist_ok=True)
    table.to_csv("results/cut_table.csv", index=False)

    # consistency check with the earlier COUNT queries
    try:
        counts = pd.read_csv("results/gaia_counts.csv")
        ref = counts[(counts.d_max_pc == cfg["d_max_pc"]) & (counts.quality_cuts)]["n_stars"].iloc[0]
        after_excess = int(table.loc[table.step.str.startswith("BP/RP excess"), "n_remaining"].iloc[0])
        print(f"\nCheck vs COUNT query: {after_excess:,} vs {ref:,} -> "
              f"{'MATCH' if after_excess == ref else 'DIFFERENCE of ' + str(after_excess - ref)}")
    except Exception as e:
        print("Count check skipped:", repr(e)[:100])

    df["split"] = assign_split(df["source_id"], cfg)
    out = Path(cfg["paths"]["processed"])
    out.mkdir(parents=True, exist_ok=True)
    sizes = []
    for name in ("train", "val", "test"):
        d = df[df["split"] == name]
        np.savez_compressed(out / f"{name}.npz",
                            source_id=d["source_id"].to_numpy(),
                            parallax=d["parallax"].to_numpy(),
                            bp_rp=d["bp_rp"].to_numpy(),
                            M_G=d["M_G"].to_numpy())
        sizes.append((name, len(d), int((d["parallax"] > 10).sum()), int((d["parallax"] > 5).sum())))
    tr = df[df["split"] == "train"][["bp_rp", "M_G"]]
    scaler = {"features": ["bp_rp", "M_G"],
              "mean": tr.mean().tolist(), "std": tr.std().tolist()}
    (out / "scaler.json").write_text(json.dumps(scaler, indent=2))
    sz = pd.DataFrame(sizes, columns=["split", "n_stars", "n_within_100pc", "n_within_200pc"])
    sz.to_csv("results/split_sizes.csv", index=False)
    print("\n", sz.to_string(index=False))
    print("\nscaler (train only):", scaler)