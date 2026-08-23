import abc
from typing import Any, AsyncGenerator, Dict, TypedDict


class DataRecord(TypedDict):
    """
    Common normalized schema for all data stream connectors.
    """

    source: str
    content: str
    author: str
    timestamp: str
    metadata: Dict[str, Any]


class DataConnector(abc.ABC):
    """
    Abstract base class for all data connectors.
    """

    @abc.abstractmethod
    async def connect(self) -> None:
        """Establish connection to the data source."""
        pass

    @abc.abstractmethod
    async def stream(self) -> AsyncGenerator[DataRecord, None]:
        """Stream normalized DataRecords from the source."""
        pass

    @abc.abstractmethod
    async def disconnect(self) -> None:
        """Close connection to the data source."""
        pass
