import os
import smtplib
from email.message import EmailMessage

from pathlib import Path
from dotenv import load_dotenv


load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")


REQUIRED_ENV = ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM_EMAIL"]


def missing_email_config():
    return [key for key in REQUIRED_ENV if not os.getenv(key)]


def send_amc_activation_email(amc_request, pdf_path):
    missing = missing_email_config()
    if missing:
        return {
            "sent": False,
            "error": "Missing email config: " + ", ".join(missing),
        }

    from_name = os.getenv("SMTP_FROM_NAME", "InnoVibe Care.EV")
    from_email = os.getenv("SMTP_FROM_EMAIL")
    to_email = amc_request.get("email")

    msg = EmailMessage()
    msg["Subject"] = "Your AMC Plan is Active — InnoVibe Care.EV"
    msg["From"] = f"{from_name} <{from_email}>"
    msg["To"] = to_email

    plain_body = (
        f"Dear {amc_request.get('customer_name')},\n\n"
        f"Your {amc_request.get('plan')} plan is now active.\n"
        f"Amount Paid: {amc_request.get('amount_paid')}\n"
        f"Activation Date: {amc_request.get('activation_date')}\n"
        f"Valid Till: {amc_request.get('valid_till')}\n\n"
        "Your receipt is attached.\n\n"
        "Thank you for choosing InnoVibe Care.EV."
    )
    html_body = f"""
    <html>
      <body style="font-family:Arial,sans-serif;color:#111827;">
        <h2 style="color:#16a34a;">Your AMC Plan is Active</h2>
        <p>Dear {amc_request.get('customer_name')},</p>
        <p>Your AMC plan has been successfully activated.</p>
        <table cellpadding="8" cellspacing="0" style="border-collapse:collapse;background:#f3f4f6;">
          <tr><td><b>Plan</b></td><td>{amc_request.get('plan')}</td></tr>
          <tr><td><b>Amount Paid</b></td><td>{amc_request.get('amount_paid')}</td></tr>
          <tr><td><b>Activation Date</b></td><td>{amc_request.get('activation_date')}</td></tr>
          <tr><td><b>Valid Till</b></td><td>{amc_request.get('valid_till')}</td></tr>
        </table>
        <p>Your AMC payment receipt is attached with this email.</p>
        <p>Thank you for choosing <b>InnoVibe Care.EV</b>.</p>
      </body>
    </html>
    """

    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    with open(pdf_path, "rb") as f:
        msg.add_attachment(
            f.read(),
            maintype="application",
            subtype="pdf",
            filename=os.path.basename(pdf_path),
        )

    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    use_ssl = port == 465

    if use_ssl:
        import ssl
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(host, port, context=context) as smtp:
            smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as smtp:
            smtp.starttls()
            smtp.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
            smtp.send_message(msg)

    return {"sent": True, "error": ""}
