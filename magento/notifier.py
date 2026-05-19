import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()


# ─── Email ─────────────────────────────────────────────────────────────────────

def send_email(subject: str, body: str, attachment_path: str | None = None) -> None:
    """Send a plain-text email report via SMTP."""
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    email_from = os.getenv("EMAIL_FROM")
    email_to = os.getenv("EMAIL_TO")

    if not all([smtp_host, smtp_user, smtp_password, email_from, email_to]):
        raise EnvironmentError("Missing one or more SMTP env vars. Check your .env file.")

    msg = MIMEMultipart()
    msg["From"] = email_from
    msg["To"] = email_to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    if attachment_path and os.path.exists(attachment_path):
        from email.mime.base import MIMEBase
        from email import encoders

        with open(attachment_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename={os.path.basename(attachment_path)}",
            )
            msg.attach(part)

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.ehlo()
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.sendmail(email_from, email_to, msg.as_string())

    print(f"✉  Email sent to {email_to}")


# ─── SMS ───────────────────────────────────────────────────────────────────────

def send_sms(message: str) -> None:
    """Send an SMS alert via Twilio."""
    try:
        from twilio.rest import Client
    except ImportError:
        raise ImportError("twilio package not installed. Run: pip install twilio")

    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_FROM")
    to_number = os.getenv("TWILIO_TO")

    if not all([account_sid, auth_token, from_number, to_number]):
        raise EnvironmentError("Missing one or more TWILIO env vars. Check your .env file.")

    client = Client(account_sid, auth_token)
    client.messages.create(body=message, from_=from_number, to=to_number)

    print(f"📱 SMS sent to {to_number}")


def sms_summary(mismatches: list[dict]) -> str:
    """Build a short SMS-friendly summary."""
    count = len(mismatches)
    if count == 0:
        return "[Digidirect] Price index audit: ✔ No mismatches found."

    affected = sorted(set(m["entity_id"] for m in mismatches))
    preview = ", ".join(str(e) for e in affected[:5])
    suffix = f" +{len(affected) - 5} more" if len(affected) > 5 else ""
    return (
        f"[Digidirect] ⚠ Price index audit: {count} mismatch(es) across "
        f"{len(affected)} product(s). entity_ids: {preview}{suffix}. Check email for full report."
    )
