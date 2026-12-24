"""Build the offline adjusted-close bundle from read-only CSV inputs."""
import csv
import json
import math
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_prices(path):
    rows = []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != "Date,Open,High,Low,Close,AdjClose,Volume".split(","):
            raise ValueError(f"{path}: unexpected header")
        for row in reader:
            day = date.fromisoformat(row["Date"]).isoformat()
            if rows and day <= rows[-1][0]:
                raise ValueError(f"{path}:{reader.line_num}: unordered date")
            raw = row["AdjClose"]
            if raw is None:
                raise ValueError(f"{path}:{reader.line_num}: incomplete row")
            if raw.strip().lower() in ("", "nan", "null"):
                continue
            price = float(raw)
            if not math.isfinite(price) or price <= 0:
                raise ValueError(f"{path}:{reader.line_num}: invalid AdjClose")
            rows.append((day, price))
    return rows


def build(root=ROOT):
    data = {}
    for path in sorted((root / "data").glob("*.csv")):
        if re.fullmatch(r"[A-Z0-9.-]+", path.stem):
            rows = read_prices(path)
            if rows:
                data[path.stem] = rows
    output = root / "site" / "data.js"
    temp = output.with_suffix(".js.tmp")
    temp.write_text("window.PRICE_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n",
                    encoding="utf-8")
    temp.replace(output)
    print(f"{output}: {len(data)} tickers, {sum(map(len, data.values()))} prices")


if __name__ == "__main__":
    build()
