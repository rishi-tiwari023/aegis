import asyncio
import email
import logging
from email.header import decode_header
from typing import AsyncGenerator

from aioimaplib import aioimaplib

from app.connectors.base import DataConnector, DataRecord

logger = logging.getLogger(__name__)


class EmailConnector(DataConnector):
    def __init__(
        self,
        host: str,
        user: str,
        password: str,
        port: int = 993,
        folder: str = "INBOX",
    ):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.folder = folder
        self.client = None
        self.is_running = False

    async def connect(self) -> None:
        logger.info(f"Connecting to IMAP server {self.host}...")
        self.client = aioimaplib.IMAP4_SSL(self.host, self.port)
        await self.client.wait_hello_from_server()
        await self.client.login(self.user, self.password)
        await self.client.select(self.folder)
        self.is_running = True

    async def stream(self) -> AsyncGenerator[DataRecord, None]:
        while self.is_running:
            _, data = await self.client.search("UNSEEN")
            if data and data[0]:
                email_ids = data[0].split()
                for e_id in email_ids:
                    _, msg_data = await self.client.fetch(
                        e_id.decode(), "(RFC822)"
                    )
                    if not msg_data:
                        continue

                    raw_email = msg_data[1]
                    msg = email.message_from_bytes(raw_email)

                    subject, encoding = decode_header(msg["Subject"])[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(
                            encoding or "utf-8", errors="ignore"
                        )

                    author = msg.get("From", "Unknown")
                    timestamp = msg.get("Date", "Unknown")

                    content = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            if content_type == "text/plain":
                                content += (
                                    part.get_payload(decode=True).decode(
                                        errors="ignore"
                                    )
                                    + "\n"
                                )
                    else:
                        content = msg.get_payload(decode=True).decode(
                            errors="ignore"
                        )

                    record: DataRecord = {
                        "source": "email",
                        "content": f"Subject: {subject}\n{content}".strip(),
                        "author": author,
                        "timestamp": timestamp,
                        "metadata": {"folder": self.folder},
                    }
                    yield record

            await asyncio.sleep(30)

    async def disconnect(self) -> None:
        logger.info("Disconnecting from IMAP server...")
        self.is_running = False
        if self.client:
            await self.client.logout()
