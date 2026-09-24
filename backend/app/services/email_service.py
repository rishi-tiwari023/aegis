import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    async def send_alert_email(to_email: str, subject: str, content: str):
        if not settings.SMTP_HOST:
            logger.warning("SMTP_HOST not set, skipping email alert.")
            return

        message = EmailMessage()
        message["From"] = settings.EMAIL_FROM
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(content)

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                use_tls=True if settings.SMTP_PORT == 465 else False,
                start_tls=True if settings.SMTP_PORT == 587 else False,
            )
            logger.info(f"Alert email sent to {to_email}")
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")


email_service = EmailService()
