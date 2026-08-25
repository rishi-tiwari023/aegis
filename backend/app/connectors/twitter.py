import asyncio
import logging
from typing import AsyncGenerator

import tweepy
from tweepy.asynchronous import AsyncStreamingClient

from app.connectors.base import DataConnector, DataRecord

logger = logging.getLogger(__name__)


class AegisStreamListener(AsyncStreamingClient):
    def __init__(self, bearer_token: str, queue: asyncio.Queue):
        super().__init__(bearer_token)
        self.queue = queue

    async def on_tweet(self, tweet):
        record: DataRecord = {
            "source": "twitter",
            "content": tweet.text,
            "author": str(tweet.author_id) if tweet.author_id else "Unknown",
            "timestamp": (
                str(tweet.created_at) if tweet.created_at else "Unknown"
            ),
            "metadata": {"tweet_id": tweet.id},
        }
        await self.queue.put(record)

    async def on_errors(self, errors):
        logger.error(f"Twitter stream error: {errors}")


class TwitterConnector(DataConnector):
    def __init__(self, bearer_token: str, keywords: list[str] = None):
        self.bearer_token = bearer_token
        self.keywords = keywords or []
        self.queue = asyncio.Queue()
        self.stream_client = AegisStreamListener(bearer_token, self.queue)

    async def connect(self) -> None:
        logger.info("Connecting to Twitter...")
        if self.keywords:
            rules = await self.stream_client.get_rules()
            if rules and rules.data:
                await self.stream_client.delete_rules(
                    [rule.id for rule in rules.data]
                )

            for kw in self.keywords:
                await self.stream_client.add_rules(tweepy.StreamRule(kw))

        self.stream_client.filter(
            expansions=["author_id"],
            tweet_fields=["created_at"],
            threaded=True,
        )

    async def stream(self) -> AsyncGenerator[DataRecord, None]:
        while True:
            record = await self.queue.get()
            yield record

    async def disconnect(self) -> None:
        logger.info("Disconnecting from Twitter...")
        self.stream_client.disconnect()
