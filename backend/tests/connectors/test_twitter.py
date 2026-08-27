from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.connectors.twitter import TwitterConnector


@pytest.mark.asyncio
async def test_twitter_connector():
    with patch(
        "app.connectors.twitter.AegisStreamListener"
    ) as mock_listener_cls:
        mock_listener = MagicMock()
        mock_listener.get_rules = AsyncMock(return_value=None)
        mock_listener.add_rules = AsyncMock()
        mock_listener.filter = MagicMock()
        mock_listener.disconnect = MagicMock()
        mock_listener_cls.return_value = mock_listener

        connector = TwitterConnector(
            bearer_token="test_token", keywords=["cybersecurity"]
        )

        await connector.connect()
        mock_listener.filter.assert_called_once()

        mock_record = {
            "source": "twitter",
            "content": "Hackers attack!",
            "author": "security_bot",
            "timestamp": "2026-09-13T12:00:00Z",
            "metadata": {"tweet_id": 12345},
        }
        await connector.queue.put(mock_record)

        records = []
        async for record in connector.stream():
            records.append(record)
            break

        assert len(records) == 1
        assert records[0]["content"] == "Hackers attack!"
        assert records[0]["source"] == "twitter"

        await connector.disconnect()
        mock_listener.disconnect.assert_called_once()
