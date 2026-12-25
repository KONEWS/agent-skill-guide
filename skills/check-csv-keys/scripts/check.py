"""Read a UTF-8 CSV and find repeated keys without disclosing their values."""

import argparse
import csv
import json
from pathlib import Path


def check(path: Path, column: str, max_examples: int) -> dict:
    first_seen = {}
    examples = []
    rows = 0
    with path.open(encoding="utf-8-sig", newline="") as source:
        records = csv.reader(source, strict=True)
        header = next(records, [])
        if not column.strip() or header.count(column) != 1:
            raise ValueError("Expected exactly one matching column in the header.")
        index = header.index(column)
        for rows, record in enumerate(records, start=1):
            if len(record) != len(header):
                raise ValueError(f"Record {rows}: unexpected number of columns.")
            key = record[index].strip()
            if not key:
                raise ValueError(f"Record {rows}: empty key.")
            if key not in first_seen:
                first_seen[key] = rows
            elif len(examples) < max_examples:
                examples.append([first_seen[key], rows])
    return {"rows": rows, "duplicate_records": rows - len(first_seen), "examples": examples}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a CSV key column for duplicates.")
    parser.add_argument("file", type=Path, help="UTF-8 CSV with a header")
    parser.add_argument("--column", required=True, help="Exact column name")
    parser.add_argument("--max-examples", type=int, choices=range(6), default=5,
                        help="Maximum record pairs to show (default: 5, 0 for counts only)")
    args = parser.parse_args()
    try:
        result = check(args.file, args.column, args.max_examples)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
