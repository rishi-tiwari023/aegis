from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ALLOWED_VERDICTS = {
    "TRUE",
    "FALSE",
    "PARTIALLY_TRUE",
    "UNVERIFIED",
}


def repair_encoding(value: str) -> str:
    replacements = {
        "Â£": "£",
        "Â": "",
        "â€”": "—",
        "â€“": "–",
        "â€™": "’",
        "â€œ": "“",
        "â€": "”",
        "â†’": "→",
        "Ã¯": "ï",
        "Ã©": "é",
    }

    for wrong, correct in replacements.items():
        value = value.replace(wrong, correct)

    return value


def clean_text(value: str) -> str:
    value = repair_encoding(value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def clean_evidence(value: str) -> str:
    value = clean_text(value)

    if "Claim:" in value:
        value = value.split("Claim:", 1)[1]

    if "Sources" in value:
        value = value.split("Sources", 1)[0]

    return value.strip()[:12000]


def normalize_record(record: dict) -> dict:
    verdict = str(record.get("verdict", "UNVERIFIED")).upper().strip()

    if verdict not in ALLOWED_VERDICTS:
        verdict = "UNVERIFIED"

    return {
        "claim": clean_text(str(record.get("claim", ""))),
        "verdict": verdict,
        "evidence": clean_evidence(str(record.get("evidence", ""))),
        "source_url": str(record.get("source_url", "")).strip(),
        "source_name": str(record.get("source_name", "")).strip(),
        "date": str(record.get("date", "")).strip()[:10],
        "topic": str(record.get("topic", "other")).strip().lower(),
    }


def process_file(input_path: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    seen_urls: set[str] = set()
    written = 0

    with input_path.open("r", encoding="utf-8") as source:
        with output_path.open("w", encoding="utf-8") as target:
            for line in source:
                if not line.strip():
                    continue

                record = normalize_record(json.loads(line))
                source_url = record["source_url"]

                if not record["claim"] or not source_url:
                    continue

                if source_url in seen_urls:
                    continue

                seen_urls.add(source_url)
                target.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )
                written += 1

    print(f"Processed {written} records into {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="ml/data/knowledge_base/raw/snopes_test.jsonl",
    )
    parser.add_argument(
        "--output",
        default="ml/data/knowledge_base/processed/snopes_test.jsonl",
    )
    args = parser.parse_args()

    process_file(Path(args.input), Path(args.output))


if __name__ == "__main__":
    main()