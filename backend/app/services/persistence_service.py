import asyncio
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel

from app.models.alert_log import AlertLog
from app.models.threat_event import ThreatEvent


class PersistenceService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.threat_collection = self.db.get_collection("threat_events")
        self.alert_collection = self.db.get_collection("alert_logs")

    async def setup_indexes(self):
        threat_indexes = [
            IndexModel(
                [("risk_score", DESCENDING), ("created_at", DESCENDING)]
            ),
            IndexModel([("content", "text")]),
            IndexModel(
                [("created_at", ASCENDING)], expireAfterSeconds=7776000
            ),  # 90 days
        ]
        await self.threat_collection.create_indexes(threat_indexes)

        alert_indexes = [
            IndexModel(
                [("created_at", ASCENDING)], expireAfterSeconds=7776000
            )  # 90 days
        ]
        await self.alert_collection.create_indexes(alert_indexes)

    async def save_threat(self, threat_event: ThreatEvent) -> str:
        threat_dict = threat_event.dict(by_alias=True, exclude_none=True)
        if "_id" not in threat_dict or threat_dict["_id"] is None:
            result = await self.threat_collection.insert_one(threat_dict)
            return str(result.inserted_id)
        else:
            await self.threat_collection.replace_one(
                {"_id": threat_dict["_id"]}, threat_dict, upsert=True
            )
            return threat_dict["_id"]

    async def save_alert(self, alert_log: AlertLog) -> str:
        alert_dict = alert_log.dict(by_alias=True, exclude_none=True)
        if "_id" not in alert_dict or alert_dict["_id"] is None:
            result = await self.alert_collection.insert_one(alert_dict)
            return str(result.inserted_id)
        else:
            await self.alert_collection.replace_one(
                {"_id": alert_dict["_id"]}, alert_dict, upsert=True
            )
            return alert_dict["_id"]

    async def query_threats(
        self, filters: Dict[str, Any], limit: int = 100
    ) -> List[ThreatEvent]:
        cursor = (
            self.threat_collection.find(filters)
            .sort("created_at", DESCENDING)
            .limit(limit)
        )
        threats = await cursor.to_list(length=limit)
        for t in threats:
            if "_id" in t:
                t["_id"] = str(t["_id"])
        return [ThreatEvent(**t) for t in threats]

    async def get_stats(self) -> Dict[str, Any]:
        stats = {}

        pipeline_hour = [
            {
                "$group": {
                    "_id": {
                        "year": {"$year": "$created_at"},
                        "month": {"$month": "$created_at"},
                        "day": {"$dayOfMonth": "$created_at"},
                        "hour": {"$hour": "$created_at"},
                    },
                    "count": {"$sum": 1},
                }
            },
            {
                "$sort": {
                    "_id.year": -1,
                    "_id.month": -1,
                    "_id.day": -1,
                    "_id.hour": -1,
                }
            },
            {"$limit": 24},
        ]
        stats["threats_per_hour"] = await self.threat_collection.aggregate(
            pipeline_hour
        ).to_list(None)

        pipeline_risk = [
            {
                "$bucket": {
                    "groupBy": "$risk_score",
                    "boundaries": [0, 0.3, 0.7, 1.0],
                    "default": "Other",
                    "output": {"count": {"$sum": 1}},
                }
            }
        ]
        stats["risk_distribution"] = await self.threat_collection.aggregate(
            pipeline_risk
        ).to_list(None)

        pipeline_source = [
            {"$group": {"_id": "$source", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": 5},
        ]
        stats["top_sources"] = await self.threat_collection.aggregate(
            pipeline_source
        ).to_list(None)

        return stats

    async def listen_for_alerts(self):
        async with self.alert_collection.watch(
            [{"$match": {"operationType": "insert"}}]
        ) as stream:
            async for change in stream:
                yield change["fullDocument"]
