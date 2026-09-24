import logging
from typing import Any, Dict

from app.api.ws.connection_manager import manager
from app.core.config import settings
from app.services.email_service import email_service

logger = logging.getLogger(__name__)


class AlertEngine:
    @staticmethod
    def determine_severity(risk_score: int) -> str:
        if risk_score >= settings.RISK_THRESHOLD_CRITICAL:
            return "CRITICAL"
        elif risk_score >= settings.RISK_THRESHOLD_HIGH:
            return "HIGH"
        elif risk_score >= settings.RISK_THRESHOLD_MEDIUM:
            return "MEDIUM"
        else:
            return "LOW"

    @staticmethod
    def get_recommended_actions(severity: str) -> list[str]:
        if severity == "CRITICAL":
            return ["Immediate Push", "Auto-quarantine", "Escalate to analyst"]
        elif severity == "HIGH":
            return ["Email Alert", "Block sender"]
        elif severity == "MEDIUM":
            return ["Dashboard Notification", "Monitor source"]
        else:
            return ["Log only"]

    @staticmethod
    async def process_threat_event(event: Dict[str, Any]):
        """
        Process a threat event and trigger appropriate alerts based on risk score.
        """
        risk_score = event.get("risk_score", 0)
        severity = AlertEngine.determine_severity(risk_score)
        actions = AlertEngine.get_recommended_actions(severity)

        event_data = {
            "threat_id": event.get("id"),
            "severity": severity,
            "risk_score": risk_score,
            "recommended_actions": actions,
            "content": event.get("content"),
            "source": event.get("source"),
        }

        logger.info(
            f"Processing threat event with severity {severity}: {event_data}"
        )

        if severity in ["MEDIUM", "HIGH", "CRITICAL"]:
            await manager.broadcast_alert(event_data)
            logger.info(f"Broadcasting to WS: {event_data}")
            pass

        if severity in ["HIGH", "CRITICAL"]:
            # Trigger email alert
            # In a real scenario, email destination might be retrieved
            # from a user db or config
            admin_email = "admin@aegis.local"
            subject = f"[{severity}] Aegis Threat Alert"
            content = (
                f"A {severity} threat was detected.\n\n"
                f"Risk Score: {risk_score}\n"
                f"Source: {event.get('source')}\n"
                f"Content: {event.get('content')}\n\n"
                f"Recommended Actions: {', '.join(actions)}"
            )
            await email_service.send_alert_email(admin_email, subject, content)


alert_engine = AlertEngine()
