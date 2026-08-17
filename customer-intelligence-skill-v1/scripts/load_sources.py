#!/usr/bin/env python3
"""
load_sources.py — normalize raw feedback exports into the canonical schema.

Reads config/data-sources.yaml, loads whichever source files you point it at,
renames raw columns to canonical roles, and writes ONE long table (one row per
interaction, `source` column says which). Sources stay INDEPENDENT: filter on
`source` before analyzing; never join or blend across sources.

Usage:
    python scripts/load_sources.py --complaints complaints.csv --transcripts calls.xlsx \
        [--surveys surveys.csv] [--config config/data-sources.yaml] [--out canonical.csv]

    python scripts/load_sources.py --complaints complaints.csv --profile-only
        → prints coverage/quality report without writing output

Output columns (canonical):
    source, record_id, customer_id, event_date, verbatim, verbatim_customer_only,
    theme_seed ("a|b" pipe-joined when multi-valued), theme_seed_detail, sentiment_label (neg / other / null),
    seg__<name> ..., m__<name> ...

The point of this script: analyses never touch raw column names. If a column is
renamed upstream, edit the YAML and re-run — nothing else changes.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml


def read_any(path: str) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xlsm", ".xls"):
        return pd.read_excel(p)
    if p.suffix.lower() == ".parquet":
        return pd.read_parquet(p)
    return pd.read_csv(p, low_memory=False)


def col(df: pd.DataFrame, name):
    """Return the named column or a null series if the config says null / column is absent."""
    if name is None:
        return pd.Series([None] * len(df), index=df.index, dtype="object")
    if name not in df.columns:
        print(f"  ! configured column '{name}' not found in file — treated as missing", file=sys.stderr)
        return pd.Series([None] * len(df), index=df.index, dtype="object")
    return df[name]


def coerce_metric(series: pd.Series, mtype: str) -> pd.Series:
    if mtype == "yes_no":
        return series.astype(str).str.strip().str.upper().map({"YES": 1, "Y": 1, "TRUE": 1, "NO": 0, "N": 0, "FALSE": 0})
    if mtype == "bool":
        return series.map(lambda v: 1 if str(v).strip().lower() in ("true", "1", "yes", "y") else (0 if pd.notna(v) else None))
    return pd.to_numeric(series, errors="coerce")


def customer_turns(text, fmt) -> str:
    """Pull only the customer's lines out of a labelled-turn transcript."""
    if not isinstance(text, str) or not fmt:
        return text if isinstance(text, str) else ""
    cust = [l.upper() for l in fmt.get("customer_labels", [])]
    if not cust:
        return text
    keep = []
    for line in re.split(r"\r?\n", text):
        m = re.match(r"^\s*([A-Za-z_ ]+?)\s*[:\-—]\s*(.*)$", line)
        if m and m.group(1).strip().upper() in cust:
            keep.append(m.group(2).strip())
    return " ".join(keep) if keep else text  # fall back to full text if labels never matched


def normalize(df: pd.DataFrame, name: str, spec: dict) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["source"] = name
    out["record_id"] = col(df, spec.get("record_id")).astype(str)
    out["customer_id"] = col(df, spec.get("customer_id"))
    out["event_date"] = pd.to_datetime(col(df, spec.get("event_date")), errors="coerce")
    if spec.get("event_date_secondary"):
        out["event_date_end"] = pd.to_datetime(col(df, spec["event_date_secondary"]), errors="coerce")
    out["verbatim"] = col(df, spec.get("verbatim")).astype("string")

    fmt = spec.get("speaker_format")
    out["verbatim_customer_only"] = out["verbatim"].map(lambda t: customer_turns(t, fmt)) if fmt else out["verbatim"]

    # theme seed — may be scalar column name or {column, delimiter}
    ts = spec.get("theme_seed")
    if isinstance(ts, dict):
        raw = col(df, ts.get("column")).astype("string")
        d = ts.get("delimiter")
        out["theme_seed"] = raw.map(lambda v: "|".join(s.strip() for s in v.split(d) if s.strip()) if isinstance(v, str) and d else (v if isinstance(v, str) else None))
    else:
        raw = col(df, ts).astype("string")
        out["theme_seed"] = raw.map(lambda v: v if isinstance(v, str) else None)
    out["theme_seed_detail"] = col(df, spec.get("theme_seed_detail")).astype("string")
    if spec.get("theme_seed_alt"):
        out["theme_seed_alt"] = col(df, spec["theme_seed_alt"]).astype("string")

    # sentiment label — {column, negative_values} or {column, scale, negative_below} or None
    sl = spec.get("sentiment_label")
    if isinstance(sl, dict) and sl.get("column"):
        raw = col(df, sl["column"])
        if "negative_values" in sl:
            negs = {str(v).upper() for v in sl["negative_values"]}
            out["sentiment_label"] = raw.map(lambda v: "neg" if str(v).upper() in negs else ("other" if pd.notna(v) else None))
        elif "negative_below" in sl:
            num = pd.to_numeric(raw, errors="coerce")
            out["sentiment_label"] = num.map(lambda v: None if pd.isna(v) else ("neg" if v < sl["negative_below"] else "other"))
            out["m__score"] = num
    else:
        out["sentiment_label"] = None

    for seg, c in (spec.get("segments") or {}).items():
        out[f"seg__{seg}"] = col(df, c)
    for m, mspec in (spec.get("metrics") or {}).items():
        out[f"m__{m}"] = coerce_metric(col(df, mspec["column"]), mspec.get("type", "num"))
    return out


def profile(frame: pd.DataFrame, cfg: dict) -> dict:
    rep = {}
    for src, g in frame.groupby("source"):
        r = {
            "rows": int(len(g)),
            "verbatim_coverage": round(float(g["verbatim"].notna().mean()), 3),
            "date_coverage": round(float(g["event_date"].notna().mean()), 3),
            "date_range": [str(g["event_date"].min())[:10], str(g["event_date"].max())[:10]] if g["event_date"].notna().any() else None,
            "customer_id_coverage": round(float(g["customer_id"].notna().mean()), 3),
            "has_theme_seed": bool(g["theme_seed"].notna().any()),
            "has_sentiment_label": bool(g["sentiment_label"].notna().any()),
            "segments": sorted(c[5:] for c in g.columns if c.startswith("seg__") and g[c].notna().any()),
            "metrics": sorted(c[3:] for c in g.columns if c.startswith("m__") and g[c].notna().any()),
        }
        if r["date_coverage"] == 0:
            r["WARNING"] = "no event_date — time-based questions cannot run on this source until config sets event_date"
        rep[src] = r
    rep["_note"] = "sources are independent — analyze and report each on its own; do not join customer_id across sources"
    rep["_defaults"] = cfg.get("defaults", {})
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(Path(__file__).resolve().parent.parent / "config" / "data-sources.yaml"))
    ap.add_argument("--out", default="canonical.csv", help="output path (.csv default; .parquet if pyarrow is installed)")
    ap.add_argument("--profile-only", action="store_true")
    # one flag per source; new sources added to YAML automatically get a flag
    cfg = yaml.safe_load(open(ap.parse_known_args()[0].config))
    for s in cfg["sources"]:
        ap.add_argument(f"--{s}", help=f"path to {cfg['sources'][s].get('display_name', s)} file")
    args = ap.parse_args()

    frames = []
    for s, spec in cfg["sources"].items():
        path = getattr(args, s)
        if not path:
            continue
        print(f"loading {s} ← {path}", file=sys.stderr)
        frames.append(normalize(read_any(path), s, spec))
    if not frames:
        sys.exit("no source files given — pass at least one of: " + ", ".join(f"--{s}" for s in cfg["sources"]))

    allf = pd.concat(frames, ignore_index=True, sort=False)
    rep = profile(allf, cfg)
    print(json.dumps(rep, indent=2, default=str))
    if not args.profile_only:
        if args.out.endswith(".parquet"):
            try:
                allf.to_parquet(args.out, index=False)
            except ImportError:
                args.out = args.out[:-8] + ".csv"
                print("pyarrow not installed — writing CSV instead", file=sys.stderr)
                allf.to_csv(args.out, index=False)
        else:
            allf.to_csv(args.out, index=False)
        print(f"\nwrote {len(allf):,} rows → {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
