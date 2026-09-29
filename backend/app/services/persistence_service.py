import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, IndexModel

from app.models.alert_log import AlertLog
from app.models.threat_event import ThreatEvent


def _severity_switch():
    return {
        "$switch": {
            "branches": [
                {"case": {"$gte": ["$risk_score", 0.9]}, "then": "critical"},
                {"case": {"$gte": ["$risk_score", 0.7]}, "then": "high"},
                {"case": {"$gte": ["$risk_score", 0.3]}, "then": "medium"},
            ],
            "default": "low",
        }
    }


class PersistenceService:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.threat_collection = self.db.get_collection("threat_events")
        self.alert_collection = self.db.get_collection("alert_logs")

        self._aggregation_cache: Dict[str, Any] = {}
        self._cache_timestamps: Dict[str, float] = {}
        self._cache_ttl_seconds = 30

    def _get_cached(self, key: str):
        cached_at = self._cache_timestamps.get(key)

        if cached_at is None:
            return None

        if time.time() - cached_at > self._cache_ttl_seconds:
            self._aggregation_cache.pop(key, None)
            self._cache_timestamps.pop(key, None)
            return None

        return self._aggregation_cache.get(key)

    def _set_cached(self, key: str, value: Any) -> None:
        self._aggregation_cache[key] = value
        self._cache_timestamps[key] = time.time()

    async def setup_indexes(self):
        threat_indexes = [
            IndexModel(
                [
                    ("risk_score", DESCENDING),
                    ("created_at", DESCENDING),
                ]
            ),
            IndexModel([("source", ASCENDING), ("created_at", DESCENDING)]),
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
        self._aggregation_cache.clear()
        self._cache_timestamps.clear()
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

    async def get_trends(
        self,
        granularity: str = "hourly",
        source: str | None = None,
        min_risk: float | None = None,
        max_risk: float | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> List[Dict[str, Any]]:
        cache_key = (
            f"trends:{granularity}:{source}:{min_risk}:{max_risk}:"
            f"{start_time}:{end_time}"
        )

        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached
        date_format = {
            "hourly": "%Y-%m-%d %H:00",
            "daily": "%Y-%m-%d",
            "weekly": "%G-W%V",
        }.get(granularity, "%Y-%m-%d %H:00")

        match_filter: Dict[str, Any] = {}

        if source:
            match_filter["source"] = source

        if min_risk is not None or max_risk is not None:
            risk_filter: Dict[str, float] = {}
            if min_risk is not None:
                risk_filter["$gte"] = min_risk
            if max_risk is not None:
                risk_filter["$lte"] = max_risk
            match_filter["risk_score"] = risk_filter

        if start_time or end_time:
            time_filter: Dict[str, datetime] = {}

            if start_time:
                time_filter["$gte"] = datetime.fromisoformat(
                    start_time.replace("Z", "+00:00")
                )

            if end_time:
                time_filter["$lte"] = datetime.fromisoformat(
                    end_time.replace("Z", "+00:00")
                )

            match_filter["created_at"] = time_filter

        pipeline = [
            {"$match": match_filter},
            {
                "$addFields": {
                    "severity": _severity_switch(),
                    "bucket": {
                        "$dateToString": {
                            "format": date_format,
                            "date": "$created_at",
                        }
                    },
                }
            },
            {
                "$group": {
                    "_id": "$bucket",
                    "total": {"$sum": 1},
                    "critical": {
                        "$sum": {
                            "$cond": [
                                {"$eq": ["$severity", "critical"]},
                                1,
                                0,
                            ]
                        }
                    },
                    "high": {
                        "$sum": {
                            "$cond": [
                                {"$eq": ["$severity", "high"]},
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
        ]

        rows = await self.threat_collection.aggregate(pipeline).to_list(None)

        result = [
            {
                "time": row["_id"],
                "total": row["total"],
                "critical": row["critical"],
                "high": row["high"],
                "telegram": row["telegram"],
                "twitter": row["twitter"],
            }
            for row in rows
        ]

        self._set_cached(cache_key, result)
        return result

    async def get_heatmap(self) -> Dict[str, Any]:
        cache_key = "heatmap"
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached
        pipeline = [
            {
                "$match": {
                    "intent": {
                        "$exists": True,
                        "$ne": None,
                    }
                }
            },
            {
                "$group": {
                    "_id": "$intent",
                    "count": {"$sum": 1},
                }
            },
            {"$sort": {"count": -1}},
        ]

        rows = await self.threat_collection.aggregate(pipeline).to_list(None)

        result = {
            "topic": [
                {
                    "label": str(row["_id"]).replace("_", " ").title(),
                    "Threats": row["count"],
                }
                for row in rows
            ],
            "region": [],
        }

        self._set_cached(cache_key, result)
        return result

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
                    "boundaries": [0, 0.3, 0.7, 0.9, 1.01],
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
