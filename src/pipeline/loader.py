"""Bulk load of the Olist CSVs, driven by the psql \\copy lines in sql/load."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_COPY_LINE = re.compile(
    r"^\\copy\s+(?P<target>[\w.]+\s*\([\w\s,]+\))\s+FROM\s+'(?P<path>[^']+)'\s+"
    r"WITH\s+(?P<options>\(.*\))\s*;?\s*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class CopySpec:
    """CopySpec — one table load: target with column list, CSV file name, COPY options."""

    target: str
    file_name: str
    options: str

    @property
    def table(self) -> str:
        return self.target.split("(")[0].strip()

    def copy_sql(self) -> str:
        return f"COPY {self.target} FROM STDIN WITH {self.options}"


def parse_copy_file(sql_path: Path) -> list[CopySpec]:
    """parse_copy_file — CopySpec for every \\copy line; any other non-comment line is an error."""
    specs = []
    for number, raw in enumerate(sql_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("--"):
            continue
        match = _COPY_LINE.match(line)
        if match is None:
            raise ValueError(f"{sql_path.name}:{number}: not a \\copy statement this loader understands")
        specs.append(CopySpec(match["target"], Path(match["path"]).name, match["options"]))
    if not specs:
        raise ValueError(f"{sql_path.name}: no \\copy statements found")
    return specs


def missing_files(specs: list[CopySpec], data_dir: Path) -> list[str]:
    """missing_files — CSV names the load needs that are not in data_dir."""
    return [spec.file_name for spec in specs if not (data_dir / spec.file_name).is_file()]


def load_tables(cursor, specs: list[CopySpec], data_dir: Path) -> dict[str, int]:
    """load_tables — stream each CSV into its table; returns rows loaded per table."""
    counts = {}
    for spec in specs:
        with open(data_dir / spec.file_name, encoding="utf-8") as handle:
            cursor.copy_expert(spec.copy_sql(), handle)
        counts[spec.table] = cursor.rowcount
    return counts
