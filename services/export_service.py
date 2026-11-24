"""Write comparison tables to CSV."""
from __future__ import annotations

import csv
from pathlib import Path

from services.comparison_service import Comparison


def write_csv(path: str | Path, header: list[str], rows: list[list[str]]) -> Path:
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def export_comparison(path: str | Path, comparison: Comparison) -> Path:
    header, body = comparison.table()
    return write_csv(path, header, body)
