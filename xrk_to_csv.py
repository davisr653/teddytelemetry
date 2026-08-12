#!/usr/bin/env python3
"""
xrk_to_csv.py

Converts AiM RaceStudio .xrk (or .xrz) telemetry log files into CSV files
that the RaceStudio-style HTML analyzer can load.

Requirements:
    pip install libxrk --break-system-packages

Usage:
    python3 xrk_to_csv.py file1.xrk file2.xrk ...
    python3 xrk_to_csv.py --outdir converted/ *.xrk

Each input file produces two outputs next to (or in --outdir):
    <name>.csv       - all channels on the shared time grid (ms), one row per sample
    <name>.meta.json - session metadata (driver, vehicle, date, venue, etc.)
"""
import argparse
import json
import os
import sys
import warnings

def convert_one(path, outdir=None):
    from libxrk import aim_xrk

    warnings.filterwarnings("ignore")  # libxrk logs noisy per-channel warnings to stderr
    log = aim_xrk(path)
    table = log.get_channels_as_table()
    df = table.to_pandas()

    base = os.path.splitext(os.path.basename(path))[0]
    outdir = outdir or os.path.dirname(os.path.abspath(path))
    os.makedirs(outdir, exist_ok=True)

    csv_path = os.path.join(outdir, base + ".csv")
    meta_path = os.path.join(outdir, base + ".meta.json")

    df.to_csv(csv_path, index=False)

    meta = dict(log.metadata.__dict__) if hasattr(log.metadata, "__dict__") else dict(log.metadata)
    # make JSON-serializable
    clean_meta = {}
    for k, v in meta.items():
        try:
            json.dumps(v)
            clean_meta[k] = v
        except TypeError:
            clean_meta[k] = str(v)
    clean_meta["_source_file"] = os.path.basename(path)
    clean_meta["_num_rows"] = int(df.shape[0])
    clean_meta["_num_channels"] = int(df.shape[1] - 1)  # minus timecodes

    with open(meta_path, "w") as f:
        json.dump(clean_meta, f, indent=2)

    return csv_path, meta_path, df.shape


def main():
    ap = argparse.ArgumentParser(description="Convert AiM .xrk files to CSV for the RaceStudio-style analyzer.")
    ap.add_argument("files", nargs="+", help="One or more .xrk/.xrz files")
    ap.add_argument("--outdir", default=None, help="Output directory (default: alongside each input file)")
    args = ap.parse_args()

    for path in args.files:
        try:
            csv_path, meta_path, shape = convert_one(path, args.outdir)
            print(f"OK  {path}  ->  {csv_path}  ({shape[0]} rows, {shape[1]} channels)")
        except Exception as e:
            print(f"FAIL {path}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
