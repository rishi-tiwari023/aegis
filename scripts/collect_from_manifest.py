from __future__ import annotations

import sys
import argparse
import importlib
import json
import time
from pathlib import Path
sys.path.insert(
    0,
    str(Path(__file__).resolve().parent),
)
from urllib.parse import urlparse



SOURCE_CONFIG = {
    "snopes.com": {
        "module": "scrape_snopes",
        "output": "snopes.jsonl",
        "topic": "other",
    },
    "politifact.com": {
        "module": "scrape_politifact",
        "output": "politifact.jsonl",
        "topic": "politics",
    },
    "fullfact.org": {
        "module": "scrape_fullfact",
        "output": "fullfact.jsonl",
        "topic": "other",
    },
    "reuters.com": {
        "module": "scrape_reuters",
        "output": "reuters.jsonl",
        "topic": "other",
    },
    "factcheck.afp.com": {
        "module": "scrape_afp",
        "output": "afp.jsonl",
        "topic": "other",
    },
    "who.int": {
        "module": "scrape_who",
        "output": "who_cdc.jsonl",
        "topic": "health",
    },
}


def find_source(url: str) -> dict | None:
    hostname = urlparse(url).netloc.lower()

    for domain, config in SOURCE_CONFIG.items():
        if domain in hostname:
            return config

    return None


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--manifest",
        default="ml/data/knowledge_base/raw/source_urls.txt",
    )

    parser.add_argument(
        "--output-dir",
        default="ml/data/knowledge_base/raw",
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
    )

    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    urls = [
        line.strip()
        for line in manifest_path.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]

    seen_urls: set[str] = set()

    for url in urls:
        if url in seen_urls:
            continue

        seen_urls.add(url)
        config = find_source(url)

        if config is None:
            print(f"Skipped unsupported source: {url}")
            continue

        try:
            module = importlib.import_module(
                config["module"]
            )

            record = module.scrape_url(
                url,
                config["topic"],
            )

            output_path = output_dir / config["output"]

            with output_path.open(
                "a",
                encoding="utf-8",
            ) as output:
                output.write(
                    json.dumps(
                        record,
                        ensure_ascii=False,
                    )
                    + "\n"
                )

            print(f"Saved: {url}")

        except Exception as error:
            print(f"Failed: {url}")
            print(f"Reason: {error}")

        time.sleep(args.delay)


if __name__ == "__main__":
    main()