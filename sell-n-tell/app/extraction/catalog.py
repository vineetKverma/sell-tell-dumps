"""The must-capture field catalog: which fields a record has, per vertical.

Read from the two catalog CSVs (reference data, kept with the golden set):
``universal_fields.csv`` (the 11 universal fields) and ``vertical_fields.csv``
(9 per vertical, with one heading row per vertical that carries no field id).
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path

VERTICALS = ("MH", "HS", "HL", "IS", "TR", "IN")
# U-03 is the per-topic status, which the record carries as its topics list.
TOPIC_STATUS_FIELD = "U-03"
PREFIXES = ("U", *VERTICALS)
_FIELD_ID = re.compile(rf"^({'|'.join(PREFIXES)})-\d{{2}}$")
# Looks like a field id but is not one; a vertical heading row is prose.
_ID_LIKE = re.compile(r"^[A-Za-z]{1,4}-?\d+$")     # PL-01, U-1, u-01
PRIORITIES = (1, 2, 3)       # the scorecard's P1 to P3


@dataclass(frozen=True)
class Field:
    id: str
    name: str
    captures: str        # "What the agent captures": the field's definition
    priority: int


CATALOG_FILES = ("universal_fields.csv", "vertical_fields.csv")


def parse_catalog_file(text: str) -> list[Field]:
    """The fields of one catalog CSV; rows without a field id (the vertical
    headings) are skipped. A missing column or a bad priority is an error."""
    rows = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""))
    missing = {"Field ID", "Field", "What the agent captures", "Priority"} - set(rows.fieldnames or ())
    if missing:
        raise ValueError(f"no column {', '.join(sorted(missing))}")
    out: list[Field] = []
    for row in rows:
        fid = (row.get("Field ID") or "").strip()
        if not _FIELD_ID.match(fid):
            # A heading row has no priority; a row with one (or an id-like id) is a
            # field whose id is wrong (an en dash, U_01, MH-1x), which would vanish silently.
            if _ID_LIKE.match(fid) or (row.get("Priority") or "").strip():
                raise ValueError(f"field id {fid[:40]!r} is not one of {', '.join(PREFIXES)} "
                                 f"and two digits, such as U-01")
            continue                    # a vertical heading
        try:
            priority = int(row["Priority"])
        except (TypeError, ValueError):
            raise ValueError(f"{fid}: priority {row['Priority']!r} is not a number") from None
        if priority not in PRIORITIES:
            raise ValueError(f"{fid}: priority {priority} is not one of {PRIORITIES}")
        name, captures = (row.get("Field") or "").strip(), (row.get("What the agent captures") or "").strip()
        if not (name and captures):
            raise ValueError(f"{fid}: the field name and what the agent captures must both be given")
        out.append(Field(fid, name, captures, priority))
    return out


def load_catalog(folder: Path) -> list[Field]:
    # Bytes, as the bucket reader: read_text would turn CRLF inside a quoted cell into LF.
    return [f for name in CATALOG_FILES
            for f in parse_catalog_file((folder / name).read_bytes().decode("utf-8-sig"))]


def fields_for(catalog: list[Field], vertical: str) -> list[Field]:
    """The universal fields (less the topic status) plus that vertical's own."""
    if vertical not in VERTICALS:
        raise ValueError(f"unknown vertical {vertical!r}; expected one of {VERTICALS}")
    return [f for f in catalog if f.id != TOPIC_STATUS_FIELD
            and (f.id.startswith("U-") or f.id.startswith(f"{vertical}-"))]
