"""Serialise ledger entries for spreadsheets and log pipelines."""

import csv
import io
import json
from dataclasses import asdict, fields

from .ledger import Entry, Ledger

COLUMNS = [f.name for f in fields(Entry)]


def to_csv(ledger: Ledger, key: str | None = None) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for entry in ledger.entries(key):
        writer.writerow(asdict(entry))
    return out.getvalue()


def to_json(ledger: Ledger, key: str | None = None) -> str:
    return json.dumps([asdict(e) for e in ledger.entries(key)], indent=2)
