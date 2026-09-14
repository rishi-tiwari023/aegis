import asyncio
import logging
from typing import AsyncGenerator

from telethon import TelegramClient, events

from app.connectors.base import DataConnector, DataRecord

logger = logging.getLogger(__name__)


class TelegramConnector(DataConnector):
    def __init__(
        self,
        api_id: int,
        api_hash: str,
        session_name: str = "anon",
        channels: list[str] = None,
    ):
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_name = session_name
        self.channels = channels or []
        self.client = TelegramClient(
            self.session_name, self.api_id, self.api_hash
        )
        self.queue = asyncio.Queue()

    async def connect(self) -> None:
        logger.info("Connecting to Telegram...")
        await self.client.start()

        @self.client.on(
            events.NewMessage(chats=self.channels if self.channels else None)
        )
        async def handler(event):
            sender = await event.get_sender()
            author = (
                sender.username
                if sender and hasattr(sender, "username")
                else "Unknown"
            )

            record: DataRecord = {
                "source": "telegram",
                "content": event.raw_text,
                "author": author,
                "timestamp": str(event.date),
                "metadata": {"chat_id": event.chat_id, "message_id": event.id},
            }
            await self.queue.put(record)

        logger.info(f"Listening on channels: {self.channels}")

    async def stream(self) -> AsyncGenerator[DataRecord, None]:
        while True:
            record = await self.queue.get()
            yield record

    async def disconnect(self) -> None:
        logger.info("Disconnecting from Telegram...")
        await self.client.disconnect()
