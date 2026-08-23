from app.connectors.base import DataConnector, DataRecord
from app.connectors.email import EmailConnector
from app.connectors.json_feed import JSONFeedConnector
from app.connectors.telegram import TelegramConnector
from app.connectors.twitter import TwitterConnector

__all__ = [
    "DataConnector",
    "DataRecord",
    "TelegramConnector",
    "TwitterConnector",
    "EmailConnector",
    "JSONFeedConnector",
]
