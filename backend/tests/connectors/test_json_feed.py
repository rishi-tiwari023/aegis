import json
import os
import tempfile

import pytest

from app.connectors.json_feed import JSONFeedConnector


@pytest.mark.asyncio
async def test_json_feed_connector():
    with tempfile.NamedTemporaryFile(
        mode="w", delete=False, suffix=".json"
    ) as tmp:
        json.dump(
            [
                {
                    "source": "custom_json",
                    "content": "Malicious payload detected in system logs",
                    "author": "sysadmin",
                    "timestamp": "2026-09-13T12:00:00Z",
                }
            ],
            tmp,
        )
        tmp_path = tmp.name

    connector = JSONFeedConnector(file_path=tmp_path, poll_interval=1)

    await connector.connect()

    records = []
    async for record in connector.stream():
        records.append(record)
        break

    await connector.disconnect()

    assert len(records) == 1
    assert records[0]["source"] == "custom_json"
    assert records[0]["content"] == "Malicious payload detected in system logs"
    assert records[0]["author"] == "sysadmin"

    os.remove(tmp_path)
