from unittest.mock import AsyncMock, patch

import pytest

from app.connectors.telegram import TelegramConnector


@pytest.mark.asyncio
async def test_telegram_connector():
    with patch("app.connectors.telegram.TelegramClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client_cls.return_value = mock_client

        connector = TelegramConnector(
            api_id=123, api_hash="abc", channels=["test_channel"]
        )

        await connector.connect()
        mock_client.start.assert_called_once()

        mock_record = {
            "source": "telegram",
            "content": "Test message",
            "author": "test_user",
            "timestamp": "2026-09-13T12:00:00Z",
            "metadata": {"chat_id": 1, "message_id": 1},
        }
        await connector.queue.put(mock_record)

        records = []
        async for record in connector.stream():
            records.append(record)
            break

        assert len(records) == 1
        assert records[0]["content"] == "Test message"
        assert records[0]["source"] == "telegram"

        await connector.disconnect()
        mock_client.disconnect.assert_called_once()
