import logging
import resend
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    def send_email(to_email: str, subject: str, body: str) -> bool:
        """
        Sends an email using the configured provider.
        - EMAIL_PROVIDER=console  → prints to terminal (local dev)
        - EMAIL_PROVIDER=resend   → sends via Resend API
        """
        if settings.EMAIL_PROVIDER == "console":
            logger.info("=" * 40)
            logger.info("EMAIL MOCK SEND")
            logger.info(f"To: {to_email}")
            logger.info(f"From: {settings.FROM_EMAIL}")
            logger.info(f"Subject: {subject}")
            logger.info("-" * 40)
            logger.info(body)
            logger.info("=" * 40)
            return True

        elif settings.EMAIL_PROVIDER == "resend":
            try:
                resend.api_key = settings.EMAIL_PROVIDER_API_KEY
                params: resend.Emails.SendParams = {
                    "from": settings.FROM_EMAIL,
                    "to": [to_email],
                    "subject": subject,
                    "text": body,
                }
                response = resend.Emails.send(params)
                logger.info(f"Email sent via Resend to {to_email}. ID: {response.get('id')}")
                return True
            except Exception as e:
                logger.error(f"Resend email failed: {e}")
                return False

        else:
            logger.error(f"Unsupported EMAIL_PROVIDER: {settings.EMAIL_PROVIDER}")
            return False


email_service = EmailService()
