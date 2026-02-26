import smtplib
from email.mime.text import MIMEText

def send_alert_email(to_email):
    sender = "your_email@gmail.com"
    password = "your_app_password"

    msg = MIMEText("Your ERP account has been locked due to multiple failed login attempts.")
    msg["Subject"] = "Account Locked Alert"
    msg["From"] = sender
    msg["To"] = to_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, to_email, msg.as_string())