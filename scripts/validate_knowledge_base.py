from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse


REQUIRED_FIELDS = {
    "claim",
    "verdict",
    "evidence",
    "source_url",
    "source_name",
    "date",
    "topic",
}

ALLOWED_VERDICTS = {
    "TRUE",
    "FALSE",
    "PARTIALLY_TRUE",
    "UNVERIFIED",
}


def is_valid_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def validate_file(path: Path) -> dict:
    total = 0
    valid = 0
    invalid = 0
    duplicate_urls = 0
    errors: list[str] = []
    seen_urls: set[str] = set()
    verdict_counts: Counter[str] = Counter()

    with path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue

            total += 1

            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                invalid += 1
                errors.append(
                    f"{path}:{line_number}: invalid JSON ({error})"
                )
                continue

            missing = REQUIRED_FIELDS - record.keys()

            if missing:
                invalid += 1
                errors.append(
                    f"{path}:{line_number}: missing fields "
                    f"{sorted(missing)}"
                )
                continue

            record_errors: list[str] = []

            if not str(record["claim"]).strip():
                record_errors.append("empty claim")

            if record["verdict"] not in ALLOWED_VERDICTS:
                record_errors.append(
                    f"invalid verdict {record['verdict']!r}"
                )

            if not str(record["evidence"]).strip():
                record_errors.append("empty evidence")

            source_url = str(record["source_url"]).strip()

            if not is_valid_url(source_url):
                record_errors.append("invalid source_url")

            if source_url in seen_urls:
                duplicate_urls += 1
                record_errors.append("duplicate source_url")
            else:
                seen_urls.add(source_url)

            if not str(record["source_name"]).strip():
                record_errors.append("empty source_name")

            if not str(record["date"]).strip():
                record_errors.append("empty date")

            if not str(record["topic"]).strip():
                record_errors.append("empty topic")

            if record_errors:
                invalid += 1
                errors.append(
                    f"{path}:{line_number}: "
                    + ", ".join(record_errors)
                )
            else:
                valid += 1
                verdict_counts[record["verdict"]] += 1

    return {
        "file": str(path),
        "total": total,
        "valid": valid,
        "invalid": invalid,
        "duplicate_urls": duplicate_urls,
        "verdict_counts": dict(verdict_counts),
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default="ml/data/knowledge_base/processed",
    )

    args = parser.parse_args()

    input_path = Path(args.input)

    if input_path.is_file():
        files = [input_path]
    else:
        files = sorted(input_path.glob("*.jsonl"))

    if not files:
        print(f"No JSONL files found in {input_path}")
        return

    total_records = 0
    total_valid = 0
    total_invalid = 0

    for file_path in files:
        result = validate_file(file_path)

        total_records += result["total"]
        total_valid += result["valid"]
        total_invalid += result["invalid"]

        print(f"\nFile: {result['file']}")
        print(f"Records: {result['total']}")
        print(f"Valid: {result['valid']}")
        print(f"Invalid: {result['invalid']}")
        print(f"Duplicate URLs: {result['duplicate_urls']}")
        print(f"Verdicts: {result['verdict_counts']}")

        for error in result["errors"][:10]:
            print(f"ERROR: {error}")

    print("\nSummary")
    print(f"Total records: {total_records}")
    print(f"Valid records: {total_valid}")
    print(f"Invalid records: {total_invalid}")

    if total_invalid:
        raise SystemExit(1)


if __name__ == "__main__":
    main()