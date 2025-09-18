# tools/email_tool.py
import smtplib
import os
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path
from dotenv import load_dotenv 
load_dotenv()
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")      # sender email
SMTP_PASS = os.getenv("SMTP_PASS")      # app password

SENDER_NAME = os.getenv("SENDER_NAME", "Clinic Scheduler")

def send_email(to_email, subject, body, attachments=None):
    if attachments is None:
        attachments=[]
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = formataddr((SENDER_NAME, SMTP_USER))
    msg['To'] = to_email
    msg.set_content(body)

    for path in attachments:
        p = Path(path)
        if not p.exists():
            continue
        with open(p, "rb") as f:
            data = f.read()
            maintype='application'
            subtype='octet-stream'
            msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=p.name)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
    return True

def send_confirmation_email(patient_email, patient_name, appointment_slot, intake_form_pdf=None):
    subject = f"Appointment Confirmed: {appointment_slot}"
    body = f"Hi {patient_name},\n\nYour appointment has been confirmed for {appointment_slot}.\nPlease find attached the intake form (if provided). Fill and return before visit.\n\nThanks."
    attachments = []
    if intake_form_pdf and Path(intake_form_pdf).exists():
        attachments.append(intake_form_pdf)
    result = send_email(patient_email, subject, body, attachments)
    if isinstance(result, bool):
        # fallback, wrap into dict
        return {"sent": result, "reason": None if result else "Unknown failure"}
    return result

def send_reminder_email(patient_email, patient_name, appointment_slot, reminder_stage=1, actions=None):
    subject = f"Reminder #{reminder_stage} for appointment on {appointment_slot}"
    body = f"Hi {patient_name},\n\nThis is reminder #{reminder_stage} for your appointment on {appointment_slot}.\n"
    if actions:
        body += "\nActions:\n" + "\n".join(actions)
    body += "\n\nRegards."
    result = send_email(patient_email, subject, body, None)
    if isinstance(result, bool):
        return {"sent": result, "reason": None if result else "Unknown failure"}
    return result
