import smtplib
import html
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from config import settings

def normalize_email_body(text: str) -> str:
    if not text:
        return ""

    text = html.unescape(text)
    text = re.sub(r"(?is)^\s*subject\s*:[^\n]*(?:\n|$)", "", text.strip())
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</p\s*>", "\n\n", text, flags=re.I)
    text = re.sub(r"<p[^>]*>", "", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def text_to_html(text: str) -> str:
    """
    Convert raw text/markdown email body into clean, responsive HTML email.
    Preserves line breaks, paragraphs, bold text (**text**), and bullet points.
    """
    if not text:
        return ""
        
    text = normalize_email_body(text)

    # If already HTML content, return as is
    if "<html" in text.lower() or "<div" in text.lower() or "<p" in text.lower():
        return text

    # Escape raw HTML characters for safety
    escaped_text = html.escape(text)

    # Convert Markdown bold **text** to <strong>text</strong>
    escaped_text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', escaped_text)
    
    # Convert Markdown italic *text* to <em>text</em>
    escaped_text = re.sub(r'\*(.*?)\*', r'<em>\1</em>', escaped_text)

    # Split into paragraphs by double newlines
    paragraphs = re.split(r'\n\s*\n', escaped_text.strip())
    
    html_paragraphs = []
    for p in paragraphs:
        # Convert single newlines inside paragraph to <br>
        p_formatted = p.replace('\n', '<br>')
        html_paragraphs.append(f'<p style="margin: 0 0 16px 0; line-height: 1.6; font-family: -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif; color: #333333; font-size: 15px;">{p_formatted}</p>')
        
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="margin: 0; padding: 20px; background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;">
    {"".join(html_paragraphs)}
</body>
</html>"""

def send_email(to_email: str, subject: str, body: str):
    plain_body = normalize_email_body(body)
    subject = re.sub(r"^\s*subject\s*:\s*", "", subject, flags=re.I).strip() or "FireReach Outreach"

    smtp_host = settings.SMTP_HOST
    smtp_port = settings.SMTP_PORT
    smtp_user = settings.SMTP_USER
    smtp_password = settings.SMTP_PASSWORD
    smtp_from = settings.SMTP_FROM

    if not all([smtp_user, smtp_password]) or "your_email" in smtp_user or "your_app_password" in smtp_password:
        print("MOCK SEND EMAIL (SMTP credentials missing or placeholders):", to_email)
        print("BODY:", body)
        return {"status": "mocked", "message": "SMTP credentials are missing or set to defaults in .env"}
        
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = smtp_from
        msg['To'] = to_email
        msg['Subject'] = subject

        # Attach plain text version
        msg.attach(MIMEText(plain_body, 'plain'))
        
        # Attach formatted HTML version
        html_content = text_to_html(plain_body)
        msg.attach(MIMEText(html_content, 'html'))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
            
        return {"status": "sent"}
    except Exception as e:
        print("Failed to send email via SMTP:", str(e))
        return {"status": "error", "message": str(e)}

