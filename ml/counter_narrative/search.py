from abc import ABC, abstractmethod
from typing import List, Optional
from ml.counter_narrative.schemas import SearchResult


class BaseSearchProvider(ABC):
    """Abstract interface for real-time search providers."""

    @abstractmethod
    async def search(
        self, query: str, max_results: int = 5
    ) -> List[SearchResult]:
        """Execute real-time search for a given query and return search results."""
        pass


class MockSearchProvider(BaseSearchProvider):
    """Mock search provider for initial development without external API calls."""

    async def search(
        self, query: str, max_results: int = 5
    ) -> List[SearchResult]:
        return []


async def search(
    query: str,
    max_results: int = 5,
    provider: Optional[BaseSearchProvider] = None,
) -> List[SearchResult]:
    """High-level search interface function."""
    if provider is None:
        provider = MockSearchProvider()
    return await provider.search(query=query, max_results=max_results)
