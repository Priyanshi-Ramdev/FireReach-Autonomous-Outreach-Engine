from email_service import normalize_email_body, text_to_html

text = "Subject: Quick note on D2C momentum\n\nHi Ivan,<br><br>I came across D2C recently. This is a test.<br><br>Worth a 15-min call?\n\nBest,<br>FireReach Agent"
print(normalize_email_body(text))
print(text_to_html(text)[:700])
