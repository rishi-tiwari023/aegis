from datetime import datetime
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

    async def get_dashboard_trends(
        self,
        granularity: str = "daily",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        allowed_granularities = {"hourly", "daily", "weekly"}
        normalized_granularity = (
            granularity.lower() if granularity else "daily"
        )
        if normalized_granularity not in allowed_granularities:
            normalized_granularity = "daily"

        date_format = {
            "hourly": "%Y-%m-%d %H:00",
            "daily": "%Y-%m-%d",
            "weekly": "%Y-W%V",
        }[normalized_granularity]

        pipeline: List[Dict[str, Any]] = []
        filters: Dict[str, Any] = {}

        if start_date or end_date:
            created_at_filter: Dict[str, Any] = {}
            if start_date:
                created_at_filter["$gte"] = datetime.fromisoformat(start_date)
            if end_date:
                created_at_filter["$lte"] = datetime.fromisoformat(end_date)
            filters["created_at"] = created_at_filter

        if filters:
            pipeline.append({"$match": filters})

        pipeline.extend(
            [
                {
                    "$project": {
                        "bucket": {
                            "$dateToString": {
                                "format": date_format,
                                "date": "$created_at",
                            }
                        },
                        "risk_score": 1,
                        "source": 1,
                    }
                },
                {
                    "$group": {
                        "_id": "$bucket",
                        "time": {"$first": "$bucket"},
                        "total": {"$sum": 1},
                        "critical": {
                            "$sum": {
                                "$cond": [{"$gte": ["$risk_score", 0.9]}, 1, 0]
                            }
                        },
                        "high": {
                            "$sum": {
                                "$cond": [
                                    {
                                        "$and": [
                                            {"$gte": ["$risk_score", 0.7]},
                                            {"$lt": ["$risk_score", 0.9]},
                                        ]
                                    },
                                    1,
                                    0,
                                ]
                            }
                        },
                        "telegram": {
                            "$sum": {
                                "$cond": [
                                    {"$eq": ["$source", "telegram"]},
                                    1,
                                    0,
                                ]
                            }
                        },
                        "twitter": {
                            "$sum": {
                                "$cond": [
                                    {"$eq": ["$source", "twitter"]},
                                    1,
                                    0,
                                ]
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
                {
                    "$project": {
                        "_id": 0,
                        "time": 1,
                        "total": 1,
                        "critical": 1,
                        "high": 1,
                        "telegram": 1,
                        "twitter": 1,
                    }
                },
            ]
        )

        if limit:
            pipeline.append({"$limit": limit})

        return await self.threat_collection.aggregate(pipeline).to_list(None)

    async def listen_for_alerts(self):
        async with self.alert_collection.watch(
            [{"$match": {"operationType": "insert"}}]
        ) as stream:
            async for change in stream:
                yield change["fullDocument"]
