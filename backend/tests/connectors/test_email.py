from unittest.mock import AsyncMock, patch

import pytest

from app.connectors.email import EmailConnector


@pytest.mark.asyncio
async def test_email_connector():
    with patch("app.connectors.email.aioimaplib.IMAP4_SSL") as mock_imap_cls:
        mock_client = AsyncMock()
        mock_client.wait_hello_from_server = AsyncMock()
        mock_client.login = AsyncMock()
        mock_client.select = AsyncMock()
        mock_client.search = AsyncMock(return_value=("OK", [b"1"]))

        raw_email_bytes = (
            b"Subject: Alert\nFrom: admin@test.com\n"
            b"Date: 2026-09-13T12:00:00Z\n\nMalware detected in endpoint A."
        )
        mock_client.fetch = AsyncMock(
            return_value=("OK", [None, raw_email_bytes])
        )

        mock_client.logout = AsyncMock()
        mock_imap_cls.return_value = mock_client

        connector = EmailConnector(
            host="imap.test.com", user="test", password="pwd"
        )
        await connector.connect()

        records = []
        async for record in connector.stream():
            records.append(record)
            break

        assert len(records) == 1
        assert records[0]["source"] == "email"
        assert "Alert" in records[0]["content"]
        assert "Malware detected" in records[0]["content"]
        assert records[0]["author"] == "admin@test.com"

        await connector.disconnect()
        mock_client.logout.assert_called_once()
