"""Convertit le relevé de prix (parquet) en backend/data/repair_prices.jsonl.

Usage (nécessite pandas + pyarrow, pas besoin dans l'app) :
    python backend/scripts/import_prices.py "C:/…/Device Issues Dataset/data/prices_checked.parquet"

Ne garde que les lignes vérifiées dont le prix minimum a été retrouvé sur la page source.
"""
import json
import math
import sys
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "data" / "repair_prices.jsonl"
KEEP = ["shop", "city", "device_type", "component", "brand", "model",
        "price_min_mad", "price_max_mad", "price_type", "price_includes", "source_url", "collected_at"]


def clean(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return value


def main(src: str) -> None:
    df = pd.read_parquet(src)
    ok = df[(df["verified"] == True) & (df["min_found"] == True) & df["price_min_mad"].notna()]  # noqa: E712
    rows = []
    for rec in ok[KEEP].to_dict("records"):
        row = {k: clean(v) for k, v in rec.items()}
        row["price_min_mad"] = int(row["price_min_mad"])
        if row["price_max_mad"] is not None:
            row["price_max_mad"] = int(row["price_max_mad"])
        rows.append(row)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} prix écrits dans {OUT} ({len(df) - len(rows)} lignes écartées)")


if __name__ == "__main__":
    main(sys.argv[1])
