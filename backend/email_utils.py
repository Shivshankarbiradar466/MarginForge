import os
import smtplib
import ssl
from email.message import EmailMessage


def smtp_configured() -> bool:
    return bool(os.getenv("SMTP_HOST", "").strip() and os.getenv("SMTP_FROM", os.getenv("SMTP_USER", "")).strip())


def send_reset_email(to_email: str, username: str, method: str, otp: str | None = None, reset_link: str | None = None) -> tuple[bool, str]:
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    from_addr = os.getenv("SMTP_FROM", user).strip()
    use_ssl = os.getenv("SMTP_USE_SSL", "false").lower() in ("1", "true", "yes")
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")

    if not host or not from_addr:
        return False, "SMTP not configured"

    msg = EmailMessage()
    msg["From"] = from_addr
    msg["To"] = to_email

    if method == "otp":
        msg["Subject"] = "MarginForge — Your password reset OTP"
        plain = (
            f"Hi {username},\n\n"
            f"Use the following 6-digit OTP to reset your MarginForge password:\n\n"
            f"    {otp}\n\n"
            "This code expires in 15 minutes and can only be used once.\n"
            "If you did not request a password reset, you can safely ignore this email.\n"
        )
        html = (
            f"<p>Hi <strong>{username}</strong>,</p>"
            "<p>Use the following 6-digit OTP to reset your <strong>MarginForge</strong> password:</p>"
            f"<p style='font-size:24px;letter-spacing:6px;font-weight:700;color:#0e8b91'>{otp}</p>"
            "<p>This code expires in 15 minutes and can only be used once.</p>"
            "<p style='color:#666;font-size:12px'>If you did not request a password reset, you can safely ignore this email.</p>"
        )
    else:
        msg["Subject"] = "MarginForge — Password reset link"
        plain = (
            f"Hi {username},\n\n"
            f"Open the link below to reset your MarginForge password:\n\n"
            f"    {reset_link}\n\n"
            "This link expires in 30 minutes and can only be used once.\n"
            "If you did not request a password reset, you can safely ignore this email.\n"
        )
        html = (
            f"<p>Hi <strong>{username}</strong>,</p>"
            "<p>Click the button below to reset your <strong>MarginForge</strong> password:</p>"
            f"<p><a href='{reset_link}' style='display:inline-block;padding:10px 18px;background:#0e8b91;color:#fff;text-decoration:none;border-radius:8px;font-weight:600'>Reset password</a></p>"
            f"<p style='font-size:12px;color:#555'>Or copy this URL:<br>{reset_link}</p>"
            "<p>This link expires in 30 minutes and can only be used once.</p>"
            "<p style='color:#666;font-size:12px'>If you did not request a password reset, you can safely ignore this email.</p>"
        )

    msg.set_content(plain)
    msg.add_alternative(html, subtype="html")

    try:
        context = ssl.create_default_context()
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, context=context, timeout=15) as server:
                if user:
                    server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=15) as server:
                server.ehlo()
                if use_tls:
                    server.starttls(context=context)
                    server.ehlo()
                if user:
                    server.login(user, password)
                server.send_message(msg)
        return True, "sent"
    except Exception as exc:
        return False, str(exc)
