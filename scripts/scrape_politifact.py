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


VERDICT_MAP = [
    ("pants on fire", "FALSE"),
    ("mostly false", "PARTIALLY_TRUE"),
    ("mostly true", "PARTIALLY_TRUE"),
    ("half true", "PARTIALLY_TRUE"),
    ("barely true", "PARTIALLY_TRUE"),
    ("false", "FALSE"),
    ("true", "TRUE"),
]


def normalize_verdict(value: str) -> str:
    value = re.sub(r"\s+", " ", value.lower()).strip()

    for label, verdict in VERDICT_MAP:
        if label in value:
            return verdict

    return "UNVERIFIED"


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


def extract_date(
    data: dict,
    soup: BeautifulSoup,
    url: str,
) -> str:
    raw_date = (
        data.get("datePublished")
        or data.get("dateModified")
        or ""
    )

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

    url_match = re.search(
        r"/factchecks/(\d{4})/([a-z]{3})/(\d{2})/",
        url,
        re.IGNORECASE,
    )

    if url_match:
        year, month, day = url_match.groups()

        try:
            return datetime.strptime(
                f"{year}-{month}-{day}",
                "%Y-%b-%d",
            ).date().isoformat()
        except ValueError:
            pass

    return ""


def extract_verdict(soup: BeautifulSoup) -> str:
    selectors = [
        ".meter-title",
        ".c-rating",
        "[class*='rating']",
        "[class*='verdict']",
        "[class*='ruling']",
    ]

    for selector in selectors:
        element = soup.select_one(selector)

        if element:
            text = element.get_text(" ", strip=True)
            verdict = normalize_verdict(text)

            if verdict != "UNVERIFIED":
                return verdict

    return "UNVERIFIED"


def extract_evidence(
    soup: BeautifulSoup,
    data: dict,
    page_text: str,
) -> str:
    article_body = data.get("articleBody", "")

    description_tag = soup.find(
        "meta",
        attrs={"property": "og:description"},
    )

    meta_description = (
        description_tag.get("content", "").strip()
        if description_tag
        else ""
    )

    evidence = article_body or meta_description or page_text

    return re.sub(r"\s+", " ", evidence).strip()[:20000]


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

    title = (
        data.get("headline")
        or (
            heading.get_text(" ", strip=True)
            if heading
            else ""
        )
    )

    page_text = soup.get_text(" ", strip=True)

    return {
        "claim": title.strip(),
        "verdict": extract_verdict(soup),
        "evidence": extract_evidence(
            soup,
            data,
            page_text,
        ),
        "source_url": url,
        "source_name": "PolitiFact",
        "date": extract_date(data, soup, url),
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
        default="other",
    )

    parser.add_argument(
        "--output",
        default="ml/data/knowledge_base/raw/politifact.jsonl",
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