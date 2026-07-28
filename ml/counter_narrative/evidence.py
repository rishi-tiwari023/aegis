import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from ml.counter_narrative.schemas import Evidence, EvidenceSet, SearchResult

RELEVANCE_WEIGHT: float = 0.50
AUTHORITY_WEIGHT: float = 0.30
RECENCY_WEIGHT: float = 0.20

HIGH_AUTHORITY_TLDS: Set[str] = {
    ".gov",
    ".edu",
    ".mil",
    ".gov.uk",
    ".gov.in",
    ".gov.au",
    ".gov.ca",
    ".gov.sg",
    ".edu.au",
    ".ac.uk",
}

HIGH_AUTHORITY_DOMAINS: Dict[str, float] = {
    # Government & International Bodies
    "who.int": 1.0,
    "un.org": 1.0,
    "cdc.gov": 1.0,
    "nih.gov": 1.0,
    "nasa.gov": 1.0,
    "europa.eu": 1.0,
    "worldbank.org": 1.0,
    "imf.org": 1.0,
    "wto.org": 1.0,
    # Fact-checking Organizations
    "factcheck.org": 0.95,
    "snopes.com": 0.95,
    "politifact.com": 0.95,
    "fullfact.org": 0.95,
    "leadstories.com": 0.95,
    # Academic & Research Institutions
    "arxiv.org": 0.90,
    "nature.com": 0.90,
    "sciencedirect.com": 0.90,
    "ncbi.nlm.nih.gov": 0.95,
    "pubmed.ncbi.nlm.nih.gov": 0.95,
    "cell.com": 0.90,
    "thelancet.com": 0.90,
    "bmj.com": 0.90,
    "frontiersin.org": 0.85,
    "pnas.org": 0.90,
    "ieee.org": 0.90,
    "springer.com": 0.90,
    "biorxiv.org": 0.85,
    "medrxiv.org": 0.85,
    "wikipedia.org": 0.85,
    "britannica.com": 0.85,
    # Major Established News Organizations & Wire Services
    "reuters.com": 0.85,
    "apnews.com": 0.85,
    "bbc.com": 0.85,
    "bbc.co.uk": 0.85,
    "bloomberg.com": 0.85,
    "afp.com": 0.85,
    "theguardian.com": 0.85,
    "nytimes.com": 0.85,
    "wsj.com": 0.85,
    "washingtonpost.com": 0.85,
    "ft.com": 0.85,
    "economist.com": 0.85,
    "npr.org": 0.85,
    "pbs.org": 0.85,
    "dw.com": 0.85,
    "france24.com": 0.85,
    "aljazeera.com": 0.85,
    "cbsnews.com": 0.85,
    "nbcnews.com": 0.85,
    "abcnews.go.com": 0.85,
    "cnn.com": 0.80,
    "time.com": 0.80,
    "forbes.com": 0.80,
    "thehindu.com": 0.85,
    "indianexpress.com": 0.85,
}

LOW_AUTHORITY_DOMAINS: Dict[str, float] = {
    "medium.com": 0.35,
    "blogspot.com": 0.30,
    "wordpress.com": 0.30,
    "substack.com": 0.40,
    "twitter.com": 0.25,
    "x.com": 0.25,
    "reddit.com": 0.25,
    "facebook.com": 0.25,
    "tiktok.com": 0.20,
    "youtube.com": 0.30,
}

STOP_WORDS: Set[str] = {
    "a",
    "about",
    "above",
    "after",
    "again",
    "against",
    "all",
    "am",
    "an",
    "and",
    "any",
    "are",
    "aren't",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "being",
    "below",
    "between",
    "both",
    "but",
    "by",
    "can't",
    "cannot",
    "could",
    "couldn't",
    "did",
    "didn't",
    "do",
    "does",
    "doesn't",
    "doing",
    "don't",
    "down",
    "during",
    "each",
    "few",
    "for",
    "from",
    "further",
    "had",
    "hadn't",
    "has",
    "hasn't",
    "have",
    "haven't",
    "having",
    "he",
    "he'd",
    "he'll",
    "he's",
    "her",
    "here",
    "here's",
    "hers",
    "herself",
    "him",
    "himself",
    "his",
    "how",
    "how's",
    "i",
    "i'd",
    "i'll",
    "i'm",
    "i've",
    "if",
    "in",
    "into",
    "is",
    "isn't",
    "it",
    "it's",
    "its",
    "itself",
    "let's",
    "me",
    "more",
    "most",
    "mustn't",
    "my",
    "myself",
    "no",
    "nor",
    "not",
    "of",
    "off",
    "on",
    "once",
    "only",
    "or",
    "other",
    "ought",
    "our",
    "ours",
    "ourselves",
    "out",
    "over",
    "own",
    "same",
    "shan't",
    "she",
    "she'd",
    "she'll",
    "she's",
    "should",
    "shouldn't",
    "so",
    "some",
    "such",
    "than",
    "that",
    "that's",
    "the",
    "their",
    "theirs",
    "them",
    "themselves",
    "then",
    "there",
    "there's",
    "these",
    "they",
    "they'd",
    "they'll",
    "they're",
    "they've",
    "this",
    "those",
    "through",
    "to",
    "too",
    "under",
    "until",
    "up",
    "very",
    "was",
    "wasn't",
    "we",
    "we'd",
    "we'll",
    "we're",
    "we've",
    "were",
    "weren't",
    "what",
    "what's",
    "when",
    "when's",
    "where",
    "where's",
    "which",
    "while",
    "who",
    "who's",
    "whom",
    "why",
    "why's",
    "with",
    "won't",
    "would",
    "wouldn't",
    "you",
    "you'd",
    "you'll",
    "you're",
    "you've",
    "your",
    "yours",
    "yourself",
    "yourselves",
}


def _normalize_url(url: Optional[str]) -> str:
    """Normalize a URL by standardizing scheme/host, stripping trailing slashes, fragments, and tracking params."""
    if not url or not isinstance(url, str):
        return ""
    try:
        url_str = url.strip()
        if not url_str:
            return ""
        parsed = urlparse(url_str)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        if scheme == "http" and netloc.endswith(":80"):
            netloc = netloc[:-3]
        elif scheme == "https" and netloc.endswith(":443"):
            netloc = netloc[:-4]

        path = parsed.path.rstrip("/")

        tracking_params = {
            "utm_source",
            "utm_medium",
            "utm_campaign",
            "utm_term",
            "utm_content",
            "gclid",
            "fbclid",
            "ref",
            "s",
            "ncid",
            "mc_cid",
            "mc_eid",
            "_hsenc",
            "_hsmi",
        }
        query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
        filtered_query = sorted(
            [(k, v) for k, v in query_pairs if k.lower() not in tracking_params]
        )
        new_query = urlencode(filtered_query)

        return urlunparse((scheme, netloc, path, parsed.params, new_query, ""))
    except Exception:
        return url.strip().lower() if url else ""


def _normalize_text(text: Optional[str]) -> str:
    """Lowercase and strip punctuation/extra whitespace from text."""
    if not text or not isinstance(text, str):
        return ""
    text_lower = text.lower()
    cleaned = re.sub(r"[^\w\s]", "", text_lower)
    return re.sub(r"\s+", " ", cleaned).strip()


def _tokenize(text: str) -> List[str]:
    """Tokenize text into lowercase alphanumeric words."""
    cleaned = re.sub(r"[^\w\s]", " ", text.lower())
    return [w for w in cleaned.split() if w and len(w) > 1]


def _extract_domain(url: Optional[str], source_name: Optional[str] = None) -> str:
    """Extract registered domain/hostname without www."""
    if url and isinstance(url, str):
        try:
            parsed = urlparse(url.strip())
            netloc = parsed.netloc.lower()
            if netloc.startswith("www."):
                netloc = netloc[4:]
            if netloc:
                return netloc
        except Exception:
            pass
    if source_name and isinstance(source_name, str):
        cleaned = source_name.strip().lower()
        if "." in cleaned:
            return cleaned.replace("www.", "")
        return cleaned
    return ""


def _score_authority(url: Optional[str], source_name: Optional[str] = None) -> float:
    """Calculate a deterministic domain authority score in [0.0, 1.0]."""
    domain = _extract_domain(url, source_name)
    if not domain:
        return 0.50

    if domain in HIGH_AUTHORITY_DOMAINS:
        return HIGH_AUTHORITY_DOMAINS[domain]

    parts = domain.split(".")
    if len(parts) > 2:
        parent_domain = ".".join(parts[-2:])
        if parent_domain in HIGH_AUTHORITY_DOMAINS:
            return HIGH_AUTHORITY_DOMAINS[parent_domain]
        parent_domain_3 = ".".join(parts[-3:])
        if parent_domain_3 in HIGH_AUTHORITY_DOMAINS:
            return HIGH_AUTHORITY_DOMAINS[parent_domain_3]

    for tld in HIGH_AUTHORITY_TLDS:
        if domain.endswith(tld):
            return 0.95

    if domain in LOW_AUTHORITY_DOMAINS:
        return LOW_AUTHORITY_DOMAINS[domain]

    for low_dom, score in LOW_AUTHORITY_DOMAINS.items():
        if domain.endswith(low_dom):
            return score

    return 0.50


def _parse_datetime(dt_val: Optional[str]) -> Optional[datetime]:
    """Parse ISO datetime string safely."""
    if not dt_val or not isinstance(dt_val, str):
        return None
    try:
        dt = datetime.fromisoformat(dt_val)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


def _score_recency(recency_info: Optional[str]) -> float:
    """Calculate a deterministic recency score based on published date."""
    if not recency_info:
        return 0.50

    parsed_dt = _parse_datetime(recency_info)
    if not parsed_dt:
        return 0.50

    now = datetime.now(timezone.utc)
    age_seconds = (now - parsed_dt).total_seconds()
    if age_seconds < 0:
        return 1.0

    age_days = age_seconds / 86400.0

    if age_days <= 1.0:
        return 1.0
    elif age_days <= 7.0:
        return 0.95
    elif age_days <= 30.0:
        return 0.85
    elif age_days <= 90.0:
        return 0.75
    elif age_days <= 180.0:
        return 0.65
    elif age_days <= 365.0:
        return 0.50
    else:
        return max(0.20, 0.50 - ((age_days - 365.0) / 1460.0))


def _token_match(term: str, target_set: Set[str]) -> bool:
    """Check if a query term matches or shares prefix with terms in target set."""
    if term in target_set:
        return True
    if len(term) >= 4:
        term_stem = term[:4]
        for target in target_set:
            if len(target) >= 4 and (
                target.startswith(term_stem) or term.startswith(target[:4])
            ):
                return True
    return False


def _score_relevance(claim: str, evidence_text: str, source_info: str) -> float:
    """Calculate token-based relevance score comparing claim against evidence content."""
    if not claim or not claim.strip():
        return 0.50

    claim_tokens = [w for w in _tokenize(claim) if w not in STOP_WORDS]
    if not claim_tokens:
        claim_tokens = _tokenize(claim)
    if not claim_tokens:
        return 0.50

    text_set = set(_tokenize(evidence_text))
    info_set = set(_tokenize(source_info))

    snippet_matches = sum(1 for t in claim_tokens if _token_match(t, text_set))
    title_matches = sum(1 for t in claim_tokens if _token_match(t, info_set))

    snippet_ratio = snippet_matches / len(claim_tokens)
    title_ratio = title_matches / len(claim_tokens)

    raw_score = (snippet_ratio * 0.70) + (title_ratio * 0.30)

    norm_claim = _normalize_text(claim)
    norm_text = _normalize_text(evidence_text)
    norm_info = _normalize_text(source_info)

    if (
        norm_claim
        and len(norm_claim) > 5
        and (norm_claim in norm_text or norm_claim in norm_info)
    ):
        raw_score += 0.20

    return max(0.0, min(1.0, raw_score))


def normalize_search_results(results: List[SearchResult]) -> List[Evidence]:
    """Convert raw search results into normalized Evidence objects."""
    evidence_list: List[Evidence] = []
    for item in results:
        source_name = (item.source or "").strip()
        title = (item.title or "").strip()

        if source_name and title:
            source_info = f"{source_name} - {title}"
        elif source_name:
            source_info = source_name
        elif title:
            source_info = title
        else:
            source_info = "Unknown Source"

        evidence = Evidence(
            source_info=source_info,
            evidence_text=(item.snippet or "").strip(),
            relevance_score=0.0,
            recency_info=item.published_at.isoformat() if item.published_at else None,
            url=item.url.strip() if item.url else None,
            source_name=source_name if source_name else None,
        )
        evidence_list.append(evidence)
    return evidence_list


def remove_duplicates(evidence_list: List[Evidence]) -> List[Evidence]:
    """Deduplicate evidence items based on URL or evidence text content."""
    seen_urls: Set[str] = set()
    seen_texts: Set[str] = set()
    seen_combos: Set[Tuple[str, str]] = set()
    unique_evidence: List[Evidence] = []

    for ev in evidence_list:
        norm_url = _normalize_url(ev.url)
        norm_text = _normalize_text(ev.evidence_text)
        source_key = _normalize_text(ev.source_name or ev.source_info)

        if norm_url and norm_url in seen_urls:
            continue

        if norm_text and len(norm_text) > 15 and norm_text in seen_texts:
            continue

        if source_key and norm_text and (source_key, norm_text) in seen_combos:
            continue

        if norm_url:
            seen_urls.add(norm_url)
        if norm_text and len(norm_text) > 15:
            seen_texts.add(norm_text)
        if source_key and norm_text:
            seen_combos.add((source_key, norm_text))

        unique_evidence.append(ev)

    return unique_evidence


def rank_evidence(
    evidence_list: List[Evidence],
    claim: str,
    max_items: Optional[int] = None,
    max_per_domain: int = 2,
) -> List[Evidence]:
    """Rank evidence items by combining relevance, authority, and recency scores."""
    if not evidence_list:
        return []

    scored_items: List[Evidence] = []
    for ev in evidence_list:
        rel_score = _score_relevance(
            claim=claim,
            evidence_text=ev.evidence_text,
            source_info=ev.source_info,
        )
        auth_score = _score_authority(url=ev.url, source_name=ev.source_name)
        rec_score = _score_recency(recency_info=ev.recency_info)

        combined = (
            (rel_score * RELEVANCE_WEIGHT)
            + (auth_score * AUTHORITY_WEIGHT)
            + (rec_score * RECENCY_WEIGHT)
        )
        clamped_score = max(0.0, min(1.0, round(combined, 4)))

        ev.relevance_score = clamped_score
        scored_items.append(ev)

    scored_items.sort(key=lambda ev: ev.relevance_score, reverse=True)

    primary_selection: List[Evidence] = []
    overflow_selection: List[Evidence] = []
    domain_counts: Dict[str, int] = {}

    for ev in scored_items:
        domain = _extract_domain(ev.url, ev.source_name) or "unknown"
        current_count = domain_counts.get(domain, 0)

        if max_per_domain <= 0 or current_count < max_per_domain:
            primary_selection.append(ev)
            domain_counts[domain] = current_count + 1
        else:
            overflow_selection.append(ev)

    final_ranked = primary_selection + overflow_selection

    if max_items is not None and max_items > 0:
        final_ranked = final_ranked[:max_items]

    return final_ranked


def prepare_evidence(
    results: List[SearchResult],
    claim: str,
    max_items: Optional[int] = 10,
) -> EvidenceSet:
    """Normalize, deduplicate, score, and rank search results to produce a populated EvidenceSet."""
    normalized = normalize_search_results(results)
    deduped = remove_duplicates(normalized)
    ranked = rank_evidence(deduped, claim=claim, max_items=max_items)
    return EvidenceSet(claim=claim, items=ranked)
