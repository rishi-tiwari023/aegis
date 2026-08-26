import asyncio
import json
import logging
import os
from datetime import datetime
from typing import AsyncGenerator

from app.connectors.base import DataConnector, DataRecord

logger = logging.getLogger(__name__)


class JSONFeedConnector(DataConnector):
    def __init__(self, file_path: str, poll_interval: int = 5):
        self.file_path = file_path
        self.poll_interval = poll_interval
        self.is_running = False
        self.last_mtime = 0

    async def connect(self) -> None:
        logger.info(f"Connecting to JSON feed at {self.file_path}...")
        self.is_running = True
        if os.path.exists(self.file_path):
            self.last_mtime = os.path.getmtime(self.file_path)

    async def stream(self) -> AsyncGenerator[DataRecord, None]:
        while self.is_running:
            if os.path.exists(self.file_path):
                current_mtime = os.path.getmtime(self.file_path)
                if current_mtime > self.last_mtime:
                    try:
                        with open(self.file_path, "r", encoding="utf-8") as f:
                            data = json.load(f)

                        if isinstance(data, list):
                            for item in data:
                                record: DataRecord = {
                                    "source": item.get("source", "json_feed"),
                                    "content": item.get("content", ""),
                                    "author": item.get("author", "Unknown"),
                                    "timestamp": item.get(
                                        "timestamp",
                                        datetime.utcnow().isoformat(),
                                    ),
                                    "metadata": item.get("metadata", {}),
                                }
                                yield record
                    except Exception as e:
                        logger.error(f"Error reading JSON feed: {e}")

                    self.last_mtime = current_mtime

            await asyncio.sleep(self.poll_interval)

    async def disconnect(self) -> None:
        logger.info("Disconnecting from JSON feed...")
        self.is_running = False
