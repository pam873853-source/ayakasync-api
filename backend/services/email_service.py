import smtplib
from email.message import EmailMessage

from backend.config import get_settings
from backend.utils.response import AppError


def email_provider_configured() -> bool:
    s = get_settings()
    return bool(s.smtp_host and s.email_from)


def send_email(to: str, subject: str, body: str) -> None:
    s = get_settings()
    if not email_provider_configured():
        raise AppError("Email provider is not configured", code=503, error_type="EMAIL_PROVIDER_NOT_CONFIGURED")
    message = EmailMessage()
    message["From"] = s.email_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20) as smtp:
        smtp.starttls()
        if s.smtp_user:
            smtp.login(s.smtp_user, s.smtp_password)
        smtp.send_message(message)
