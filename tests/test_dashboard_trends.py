import asyncio

from backend.app.services.persistence_service import PersistenceService


class FakeAggregateResult:
    def __init__(self, rows):
        self.rows = rows

    async def to_list(self, _):
        return self.rows


class FakeThreatCollection:
    def __init__(self):
        self.pipeline = None

    def aggregate(self, pipeline):
        self.pipeline = pipeline
        return FakeAggregateResult(
            [
                {
                    "_id": "2026-09-10 12:00",
                    "total": 5,
                    "critical": 1,
                    "high": 2,
                    "telegram": 3,
                    "twitter": 1,
                }
            ]
        )


class FakeDatabase:
    def __init__(self):
        self.threats = FakeThreatCollection()

    def get_collection(self, name):
        if name == "threat_events":
            return self.threats
        return object()


def test_get_trends_returns_dashboard_shape():
    service = PersistenceService(FakeDatabase())

    result = asyncio.run(service.get_trends("hourly"))

    assert result == [
        {
            "time": "2026-09-10 12:00",
            "total": 5,
            "critical": 1,
            "high": 2,
            "telegram": 3,
            "twitter": 1,
        }
    ]


def test_get_trends_uses_daily_format():
    db = FakeDatabase()
    service = PersistenceService(db)

    asyncio.run(service.get_trends("daily"))

    add_fields = db.threats.pipeline[1]["$addFields"]
    assert add_fields["bucket"]["$dateToString"]["format"] == "%Y-%m-%d"


def test_get_trends_uses_weekly_format():
    db = FakeDatabase()
    service = PersistenceService(db)

    asyncio.run(service.get_trends("weekly"))

    add_fields = db.threats.pipeline[1]["$addFields"]
    assert add_fields["bucket"]["$dateToString"]["format"] == "%G-W%V"


def test_get_heatmap_returns_topic_counts():
    class HeatmapCollection:
        def aggregate(self, pipeline):
            return FakeAggregateResult(
                [
                    {"_id": "phishing", "count": 4},
                    {"_id": "disinformation", "count": 2},
                ]
            )

    class HeatmapDatabase:
        def get_collection(self, name):
            if name == "threat_events":
                return HeatmapCollection()
            return object()

    service = PersistenceService(HeatmapDatabase())

    result = asyncio.run(service.get_heatmap())

    assert result == {
        "topic": [
            {"label": "Phishing", "Threats": 4},
            {"label": "Disinformation", "Threats": 2},
        ],
        "region": [],
    }


def test_get_trends_applies_filters():
    db = FakeDatabase()
    service = PersistenceService(db)

    asyncio.run(
        service.get_trends(
            granularity="hourly",
            source="telegram",
            min_risk=0.7,
            max_risk=0.95,
            start_time="2026-09-20T00:00:00Z",
            end_time="2026-09-27T23:59:59Z",
        )
    )

    match_stage = db.threats.pipeline[0]["$match"]

    assert match_stage["source"] == "telegram"
    assert match_stage["risk_score"] == {
        "$gte": 0.7,
        "$lte": 0.95,
    }
    assert "created_at" in match_stage
