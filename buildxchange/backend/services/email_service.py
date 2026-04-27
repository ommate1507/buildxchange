"""
BuildXchange — email_service.py

- Uses standard smtplib (synchronous) run in a thread pool via asyncio
- If SMTP is not configured -> prints OTP to terminal (dev mode)
- If SMTP fails -> still prints OTP to terminal as fallback
- ALWAYS returns the OTP code so it gets saved to DB

HOW TO CONFIGURE REAL EMAIL:
  1. Go to https://myaccount.google.com/apppasswords
  2. Create an App Password for "BuildXchange"
  3. In backend/.env set:
       SMTP_USER=youremail@gmail.com
       SMTP_PASSWORD=xxxx xxxx xxxx xxxx  (the 16-char app password)
"""

import random
import string
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from core.config import settings


def _generate_otp(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


def _otp_html(otp: str) -> str:
    return f"""
<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#f4f4f4;font-family:Arial,sans-serif">
<table width="100%" cellpadding="0" cellspacing="0">
  <tr>
    <td align="center" style="padding:40px 20px">
      <table width="480" cellpadding="0" cellspacing="0"
             style="background:#ffffff;border-radius:12px;
                    border:1px solid #e3e2de;overflow:hidden">
        <tr>
          <td style="background:#0B1E12;padding:24px 32px">
            <h1 style="margin:0;font-size:22px;color:#ffffff;font-weight:700">
              Build<span style="color:#F97D3C">X</span>change
            </h1>
            <p style="margin:4px 0 0;font-size:13px;color:rgba(255,255,255,0.5)">
              Construction Materials Marketplace
            </p>
          </td>
        </tr>
        <tr>
          <td style="padding:32px">
            <p style="margin:0 0 8px;font-size:15px;font-weight:600;color:#181715">
              Your Email Verification Code
            </p>
            <p style="margin:0 0 28px;font-size:14px;color:#6B6A65;line-height:1.6">
              Use the code below to verify your email and complete your
              BuildXchange registration. This code expires in <strong>10 minutes</strong>.
            </p>
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td align="center"
                    style="background:#FDF0EA;border:2px solid #F0C4AD;
                           border-radius:10px;padding:28px">
                  <span style="font-family:Courier New,monospace;
                               font-size:44px;font-weight:700;
                               letter-spacing:16px;color:#D4500A">
                    {otp}
                  </span>
                </td>
              </tr>
            </table>
            <p style="margin:24px 0 0;font-size:12px;color:#9A9892;line-height:1.6">
              If you did not request this, you can safely ignore this email.<br>
              Do not share this code with anyone.
            </p>
          </td>
        </tr>
        <tr>
          <td style="background:#F9F9F8;padding:16px 32px;border-top:1px solid #E3E2DE">
            <p style="margin:0;font-size:11px;color:#9A9892">
              BuildXchange -- India's Circular Economy for Construction Materials<br>
              This is an automated email, please do not reply.
            </p>
          </td>
        </tr>
      </table>
    </td>
  </tr>
</table>
</body>
</html>"""


def send_email_otp(email: str) -> tuple[str, bool]:
    """
    Generate and send OTP email.
    Returns (otp, dev_mode). dev_mode=True means OTP printed to terminal.
    """
    otp = _generate_otp()
    fallback = False

    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        _print_dev_otp(email, otp, reason="SMTP not configured in .env")
        return otp, True

    try:
        msg            = MIMEMultipart("alternative")
        msg["Subject"] = f"{otp} is your BuildXchange verification code"
        msg["From"]    = f"{settings.EMAIL_FROM_NAME} <{settings.SMTP_USER}>"
        msg["To"]      = email

        plain = f"Your BuildXchange verification code is: {otp}\nExpires in 10 minutes."
        msg.attach(MIMEText(plain, "plain"))
        msg.attach(MIMEText(_otp_html(otp), "html"))

        context = ssl.create_default_context()
        with smtplib.SMTP(settings.SMTP_HOST, int(settings.SMTP_PORT), timeout=20) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USER, email, msg.as_string())

        print(f"\n[EMAIL] OTP sent to {email}  |  OTP={otp}\n")

    except smtplib.SMTPAuthenticationError:
        print("\n[EMAIL ERROR] Gmail auth failed. Use an App Password.")
        print("  See: https://myaccount.google.com/apppasswords")
        _print_dev_otp(email, otp, reason="SMTP auth failed")
        fallback = True

    except smtplib.SMTPException as e:
        print(f"\n[EMAIL ERROR] SMTP error: {e}")
        _print_dev_otp(email, otp, reason="SMTP error")
        fallback = True

    except OSError as e:
        print(f"\n[EMAIL ERROR] Network error: {e}")
        _print_dev_otp(email, otp, reason="Network error")
        fallback = True

    except Exception as e:
        print(f"\n[EMAIL ERROR] {type(e).__name__}: {e}")
        _print_dev_otp(email, otp, reason="Unexpected error")
        fallback = True

    return otp, fallback


def _print_dev_otp(email: str, otp: str, reason: str = "") -> None:
    print(f"\n{'='*60}")
    print(f"  OTP FOR : {email}")
    print(f"  CODE    : {otp}")
    if reason:
        print(f"  Reason  : {reason}")
    print(f"  Expires in 10 minutes")
    print(f"{'='*60}\n")


async def send_order_confirmation(email: str, order_id: str, total: float) -> None:
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        print(f"[DEV] Order #{order_id[:8].upper()} confirmed -- Rs.{total:,.0f} -- {email}")
        return

    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto;
                padding:32px;background:#fff;border:1px solid #e3e2de;border-radius:12px">
      <h2 style="font-size:20px;color:#181715;margin:0 0 16px">
        Build<span style="color:#D4500A">X</span>change -- Order Confirmed
      </h2>
      <p style="color:#4A4945;margin-bottom:10px">
        Your order <strong>#{order_id[:8].upper()}</strong> has been placed successfully.
      </p>
      <p style="font-size:20px;font-weight:700;color:#D4500A;margin-bottom:20px">
        Total: Rs.{total:,.0f}
      </p>
      <p style="color:#9A9892;font-size:12px">
        Track your delivery in the BuildXchange dashboard.
      </p>
    </div>"""

    msg            = MIMEMultipart("alternative")
    msg["Subject"] = f"Order #{order_id[:8].upper()} confirmed -- BuildXchange"
    msg["From"]    = f"{settings.EMAIL_FROM_NAME} <{settings.SMTP_USER}>"
    msg["To"]      = email
    msg.attach(MIMEText(html, "html"))

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(settings.SMTP_HOST, int(settings.SMTP_PORT), timeout=20) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_USER, email, msg.as_string())
        print(f"[EMAIL] Order confirmation sent to {email}")
    except Exception as e:
        print(f"[EMAIL ERROR] Order confirmation failed: {e}")
