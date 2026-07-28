import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from ddgs import DDGS

from ml.counter_narrative.schemas import SearchResult

logger = logging.getLogger(__name__)


def _parse_published_at(date_val: Optional[str]) -> Optional[datetime]:
    """Parse ISO date string into a timezone-aware datetime object."""
    if not date_val:
        return None
    try:
        dt = datetime.fromisoformat(str(date_val).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _extract_source(url: str, raw_source: Optional[str]) -> str:
    """Extract a clean source name from publisher metadata or URL domain."""
    if raw_source and str(raw_source).strip():
        return str(raw_source).strip()
    if url:
        try:
            parsed = urlparse(url)
            netloc = parsed.netloc
            if netloc.startswith("www."):
                netloc = netloc[4:]
            return netloc
        except Exception:
            pass
    return ""


class BaseSearchProvider(ABC):
    """Abstract interface for real-time search providers."""

    @abstractmethod
    async def search(
        self, query: str, max_results: int = 5, **kwargs: Any
    ) -> List[SearchResult]:
        """Execute real-time search for a given query and return search results."""
        pass


class MockSearchProvider(BaseSearchProvider):
    """Mock search provider for initial development and unit testing without external API calls."""

    async def search(
        self, query: str, max_results: int = 5, **kwargs: Any
    ) -> List[SearchResult]:
        return []


class DDGSSearchProvider(BaseSearchProvider):
    """Real-time web and news search provider powered by DuckDuckGo (DDGS)."""

    def __init__(
        self,
        region: str = "wt-wt",
        safesearch: str = "moderate",
        timelimit: Optional[str] = None,
    ):
        self.region = region
        self.safesearch = safesearch
        self.timelimit = timelimit

    def _sync_web_search(
        self,
        query: str,
        max_results: int,
        region: str,
        safesearch: str,
        timelimit: Optional[str],
    ) -> List[Dict[str, Any]]:
        """Synchronous web/text search invocation using DDGS."""
        ddg = DDGS()
        kwargs: Dict[str, Any] = {
            "region": region,
            "safesearch": safesearch,
            "max_results": max_results,
        }
        if timelimit:
            kwargs["timelimit"] = timelimit
        results = ddg.text(query, **kwargs)
        return list(results) if results else []

    def _sync_news_search(
        self,
        query: str,
        max_results: int,
        region: str,
        safesearch: str,
        timelimit: Optional[str],
    ) -> List[Dict[str, Any]]:
        """Synchronous news search invocation using DDGS."""
        ddg = DDGS()
        kwargs: Dict[str, Any] = {
            "region": region,
            "safesearch": safesearch,
            "max_results": max_results,
        }
        if timelimit:
            kwargs["timelimit"] = timelimit
        results = ddg.news(query, **kwargs)
        return list(results) if results else []

    async def search_web(
        self,
        query: str,
        max_results: int = 5,
        region: Optional[str] = None,
        safesearch: Optional[str] = None,
        timelimit: Optional[str] = None,
    ) -> List[SearchResult]:
        """Execute asynchronous web search."""
        if not query or not query.strip():
            return []

        r_region = region or self.region
        r_safesearch = safesearch or self.safesearch
        r_timelimit = timelimit if timelimit is not None else self.timelimit

        try:
            raw_results = await asyncio.to_thread(
                self._sync_web_search,
                query.strip(),
                max_results,
                r_region,
                r_safesearch,
                r_timelimit,
            )
        except Exception as exc:
            logger.error("DDGS web search failed for query '%s': %s", query, exc)
            return []

        search_results: List[SearchResult] = []
        now = datetime.now(timezone.utc)
        for item in raw_results:
            if not isinstance(item, dict):
                continue
            url = item.get("href") or item.get("url") or ""
            title = item.get("title") or ""
            snippet = item.get("body") or item.get("snippet") or ""
            source = _extract_source(url, item.get("source"))
            pub_date = _parse_published_at(item.get("date"))

            search_results.append(
                SearchResult(
                    title=title,
                    url=url,
                    source=source,
                    snippet=snippet,
                    published_at=pub_date,
                    retrieved_at=now,
                )
            )
        return search_results

    async def search_news(
        self,
        query: str,
        max_results: int = 5,
        region: Optional[str] = None,
        safesearch: Optional[str] = None,
        timelimit: Optional[str] = None,
    ) -> List[SearchResult]:
        """Execute asynchronous news search for current/recent claims."""
        if not query or not query.strip():
            return []

        r_region = region or self.region
        r_safesearch = safesearch or self.safesearch
        r_timelimit = timelimit if timelimit is not None else self.timelimit

        try:
            raw_results = await asyncio.to_thread(
                self._sync_news_search,
                query.strip(),
                max_results,
                r_region,
                r_safesearch,
                r_timelimit,
            )
        except Exception as exc:
            logger.error("DDGS news search failed for query '%s': %s", query, exc)
            return []

        search_results: List[SearchResult] = []
        now = datetime.now(timezone.utc)
        for item in raw_results:
            if not isinstance(item, dict):
                continue
            url = item.get("url") or item.get("href") or ""
            title = item.get("title") or ""
            snippet = item.get("body") or item.get("snippet") or ""
            source = _extract_source(url, item.get("source"))
            pub_date = _parse_published_at(item.get("date"))

            search_results.append(
                SearchResult(
                    title=title,
                    url=url,
                    source=source,
                    snippet=snippet,
                    published_at=pub_date,
                    retrieved_at=now,
                )
            )
        return search_results

    async def search(
        self,
        query: str,
        max_results: int = 5,
        search_type: str = "web",
        region: Optional[str] = None,
        safesearch: Optional[str] = None,
        timelimit: Optional[str] = None,
        **kwargs: Any,
    ) -> List[SearchResult]:
        """Primary search method dispatching to web or news search based on search_type."""
        if search_type == "news":
            return await self.search_news(
                query=query,
                max_results=max_results,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
            )
        return await self.search_web(
            query=query,
            max_results=max_results,
            region=region,
            safesearch=safesearch,
            timelimit=timelimit,
        )


async def search(
    query: str,
    max_results: int = 5,
    search_type: str = "web",
    provider: Optional[BaseSearchProvider] = None,
    **kwargs: Any,
) -> List[SearchResult]:
    """High-level search interface function."""
    if provider is None:
        provider = DDGSSearchProvider()
    if isinstance(provider, DDGSSearchProvider):
        return await provider.search(
            query=query, max_results=max_results, search_type=search_type, **kwargs
        )
    return await provider.search(query=query, max_results=max_results, **kwargs)
