from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path

import requests
from bs4 import BeautifulSoup

VERDICTS = {
    "TRUE": r"\b(true|correct|accurate)\b",
    "FALSE": r"\b(false|fake|incorrect|wrong)\b",
    "PARTIALLY_TRUE": r"\b(partly true|partially true|mostly true|mixture)\b",
    "UNVERIFIED": r"\b(unverified|unknown|undetermined)\b",
}


def extract_jsonld(soup: BeautifulSoup) -> dict:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or script.get_text())
        except json.JSONDecodeError:
            continue

        items = data if isinstance(data, list) else [data]
        for item in items:
            if isinstance(item, dict):
                if "@graph" in item:
                    for graph_item in item["@graph"]:
                        if isinstance(graph_item, dict):
                            return graph_item
                return item

    return {}


def infer_verdict(text: str) -> str:
    match = re.search(
        r"(?:verdict|rating|truth[- ]o[- ]meter)\s*[:\-]\s*"
        r"(true|false|partially true|partly true|mostly true|"
        r"unverified|unknown|undetermined)",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return "UNVERIFIED"

    value = match.group(1).lower()

    if value == "true":
        return "TRUE"
    if value == "false":
        return "FALSE"
    if value in {"partly true", "partially true", "mostly true"}:
        return "PARTIALLY_TRUE"

    return "UNVERIFIED"


def scrape_url(url: str, topic: str) -> dict:
    response = requests.get(
        url,
        headers={
            "User-Agent": "AEGIS-fact-check-research/1.0"
        },
        timeout=30,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    metadata = extract_jsonld(soup)

    headline = (
        metadata.get("headline")
        or (soup.find("h1").get_text(" ", strip=True)
            if soup.find("h1") else "")
    )

    published_date = (
        metadata.get("datePublished")
        or date.today().isoformat()
    )

    page_text = soup.get_text(" ", strip=True)
    verdict = infer_verdict(page_text)

    return {
        "claim": headline,
        "verdict": verdict,
        "evidence": page_text[:20000],
        "source_url": url,
        "source_name": "Snopes",
        "date": published_date[:10],
        "topic": topic,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", action="append", required=True)
    parser.add_argument("--topic", default="other")
    parser.add_argument(
        "--output",
        default="ml/data/knowledge_base/raw/snopes.jsonl",
    )
    parser.add_argument("--delay", type=float, default=2.0)
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("a", encoding="utf-8") as output_file:
        for url in args.url:
            try:
                record = scrape_url(url, args.topic)
                output_file.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(f"Collected: {url}")
            except requests.RequestException as error:
                print(f"Request failed for {url}: {error}")
            except Exception as error:
                print(f"Parsing failed for {url}: {error}")

            time.sleep(args.delay)


if __name__ == "__main__":
    main()