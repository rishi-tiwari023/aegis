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


def extract_meta_description(soup: BeautifulSoup) -> str:
    for attributes in [
        {"property": "og:description"},
        {"name": "description"},
    ]:
        tag = soup.find("meta", attrs=attributes)

        if tag and tag.get("content"):
            return normalize_text(tag["content"])

    return ""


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

    article_body = normalize_text(
        str(data.get("articleBody") or "")
    )

    meta_description = extract_meta_description(soup)

    evidence = article_body or meta_description

    if not evidence:
        evidence = normalize_text(
            soup.get_text(" ", strip=True)
        )

    return {
        "claim": title,
        "verdict": "UNVERIFIED",
        "evidence": evidence[:20000],
        "source_url": url,
        "source_name": "WHO/CDC",
        "date": extract_date(data, soup),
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

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("a", encoding="utf-8") as output:
        for index, url in enumerate(args.url):
            try:
                record = scrape_url(url, args.topic)

                output.write(
                    json.dumps(
                        record,
                        ensure_ascii=False,
                    )
                    + "\n"
                )

                print(f"Saved: {url}")

            except requests.RequestException as error:
                print(f"Request failed for {url}: {error}")

            except Exception as error:
                print(f"Could not process {url}: {error}")

            if index < len(args.url) - 1:
                time.sleep(args.delay)


if __name__ == "__main__":
    main()