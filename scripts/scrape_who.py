from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": "AEGIS fact-check research bot/1.0"
}


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def first_json_ld(soup: BeautifulSoup) -> dict:
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue

        if isinstance(data, dict):
            return data

        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    return item

    return {}


def extract_date(data: dict, soup: BeautifulSoup) -> str:
    raw_date = (
        data.get("datePublished")
        or data.get("dateModified")
        or ""
    )

    if not raw_date:
        for attributes in [
            {"property": "article:published_time"},
            {"property": "article:modified_time"},
            {"name": "date"},
            {"name": "DC.date"},
        ]:
            tag = soup.find("meta", attrs=attributes)

            if tag and tag.get("content"):
                raw_date = tag["content"]
                break

    if not raw_date:
        time_tag = soup.find("time")
        raw_date = time_tag.get("datetime", "") if time_tag else ""

    if raw_date:
        try:
            return datetime.fromisoformat(
                str(raw_date).replace("Z", "+00:00")
            ).date().isoformat()
        except ValueError:
            pass

    page_text = soup.get_text(" ", strip=True)

    visible_date = re.search(
        r"\b(\d{1,2} [A-Z][a-z]+ \d{4})\b",
        page_text,
    )

    if visible_date:
        try:
            return datetime.strptime(
                visible_date.group(1),
                "%d %B %Y",
            ).date().isoformat()
        except ValueError:
            pass

    return ""


def extract_evidence(soup: BeautifulSoup) -> str:
    """Extract the article body without using page descriptions."""
    article = soup.select_one(".sf-detail-body-wrapper")

    if article is None:
        article = soup.find("article")

    if article is None:
        raise ValueError("WHO article body was not found.")

    for element in article.select(
        "script, style, nav, form, button"
    ):
        element.decompose()

    evidence = normalize_text(
        article.get_text(" ", strip=True)
    )

    if not evidence:
        raise ValueError("WHO article body is empty.")

    return evidence


def scrape_url(url: str, topic: str) -> dict:
    response = requests.get(
        url,
        headers=HEADERS,
        timeout=60,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "html.parser")
    data = first_json_ld(soup)

    heading = soup.find("h1")

    title = normalize_text(
        str(
            data.get("headline")
            or (
                heading.get_text(" ", strip=True)
                if heading
                else ""
            )
        )
    )

    if not title:
        raise ValueError("WHO article title was not found.")

    # Extract the date before removing elements from the article.
    published_date = extract_date(data, soup)
    evidence = extract_evidence(soup)

    return {
        "claim": title,
        # WHO reference articles are not rated fact-check claims.
        "verdict": "UNVERIFIED",
        "evidence": evidence,
        "source_url": url,
        "source_name": "WHO",
        "date": published_date,
        "topic": topic.lower(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--url",
        action="append",
        required=True,
    )

    parser.add_argument(
        "--topic",
        default="health",
    )

    parser.add_argument(
        "--output",
        default="ml/data/knowledge_base/raw/who_cdc.jsonl",
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
    )

    args = parser.parse_args()

    if args.delay < 0:
        parser.error("--delay must be zero or greater")

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    failures = 0

    with output_path.open("a", encoding="utf-8") as output:
        for index, url in enumerate(args.url):
            try:
                record = scrape_url(url, args.topic)

                output.write(
                    json.dumps(record, ensure_ascii=False)
                    + "\n"
                )
                output.flush()

                print(f"Saved: {url}")

            except requests.RequestException as error:
                failures += 1
                print(f"Request failed for {url}: {error}")

            except Exception as error:
                failures += 1
                print(f"Could not process {url}: {error}")

            if index < len(args.url) - 1:
                time.sleep(args.delay)

    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()