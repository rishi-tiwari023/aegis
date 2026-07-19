import unittest
from datetime import datetime

import mongomock_motor
from bson import ObjectId

from app.models.alert_log import AlertLog
from app.models.threat_event import AgentDecision, ThreatEvent
from app.services.persistence_service import PersistenceService


class TestPersistenceService(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        client = mongomock_motor.AsyncMongoMockClient()
        db = client.get_database("test_db")
        self.service = PersistenceService(db)

    async def test_save_threat(self):
        event = ThreatEvent(
            source="telegram",
            content="suspicious message",
            risk_score=0.8,
            intent="phishing",
            agent_decisions=[
                AgentDecision(agent_name="Observer", action="forward"),
                AgentDecision(agent_name="RiskAgent", action="flag"),
            ],
        )
        inserted_id = await self.service.save_threat(event)
        self.assertIsNotNone(inserted_id)

        saved = await self.service.threat_collection.find_one(
            {"_id": ObjectId(inserted_id)}
        )
        self.assertEqual(saved["source"], "telegram")
        self.assertEqual(saved["risk_score"], 0.8)
        self.assertEqual(len(saved["agent_decisions"]), 2)

    async def test_save_alert(self):
        alert = AlertLog(
            threat_event_id="dummy_id",
            alert_type="high_risk",
            severity="HIGH",
            message="A high risk event was detected",
        )
        inserted_id = await self.service.save_alert(alert)
        self.assertIsNotNone(inserted_id)

        saved = await self.service.alert_collection.find_one(
            {"_id": ObjectId(inserted_id)}
        )
        self.assertEqual(saved["severity"], "HIGH")

    async def test_query_threats(self):
        await self.service.threat_collection.insert_many(
            [
                {
                    "source": "twitter",
                    "content": "t1",
                    "risk_score": 0.9,
                    "created_at": datetime.utcnow(),
                },
                {
                    "source": "email",
                    "content": "t2",
                    "risk_score": 0.2,
                    "created_at": datetime.utcnow(),
                },
            ]
        )

        results = await self.service.query_threats(
            {"risk_score": {"$gt": 0.5}}
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].source, "twitter")

    async def test_get_dashboard_trends_returns_chart_series(self):
        now = datetime.utcnow()
        await self.service.threat_collection.insert_many(
            [
                {
                    "source": "telegram",
                    "content": "t1",
                    "risk_score": 0.95,
                    "created_at": now,
                },
                {
                    "source": "twitter",
                    "content": "t2",
                    "risk_score": 0.82,
                    "created_at": now,
                },
                {
                    "source": "telegram",
                    "content": "t3",
                    "risk_score": 0.61,
                    "created_at": now,
                },
                {
                    "source": "email",
                    "content": "t4",
                    "risk_score": 0.15,
                    "created_at": now,
                },
            ]
        )

        trends = await self.service.get_dashboard_trends(granularity="daily")

        self.assertIsInstance(trends, list)
        self.assertGreater(len(trends), 0)
        self.assertIn("time", trends[0])
        self.assertIn("total", trends[0])
        self.assertIn("critical", trends[0])
        self.assertIn("high", trends[0])
        self.assertIn("telegram", trends[0])
        self.assertIn("twitter", trends[0])

    async def test_setup_indexes(self):
        await self.service.setup_indexes()
        self.assertTrue(True)
