# tools/reminder.py
from tools import email_tool
import time
import pandas as pd
import os

APPT_FILE = "outputs/appointments.xlsx"

def send_reminders():
    if not os.path.exists(APPT_FILE):
        print("No appointments to remind.")
        return
    df = pd.read_excel(APPT_FILE)
    # Example: loop appointments and send reminders now.
    for idx,row in df.iterrows():
        # For demo we send three reminders sequentially (in reality you'd schedule by date)
        patient_email = "placeholder@gmail.com"  # map patient_id -> email via patients.csv if needed
        for stage in [1,2,3]:
            actions=[]
            if stage==2:
                actions.append("Have you filled the intake form?")
            if stage==3:
                actions.append("Is your visit still confirmed? If not, why?")
            email_tool.send_reminder_email(row.get("patient_id","unknown")+"@gmail.com", row.get("patient_id","Patient"), row.get("slot","unknown"), reminder_stage=stage, )
            print("Sent reminder stage", stage, "for", row.get("appointment_id"))
