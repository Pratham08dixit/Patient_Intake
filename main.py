# main.py
import pandas as pd
import os
from tools.validation import validate_dob, validate_mobile, validate_gmail
from tools import calendar, email as email_tool  # note your module path
from data import generate
from datetime import datetime

DATA_DIR = "data"
INTAKE_PDF_PATH = "C:\\Users\\prath\\OneDrive\\Desktop\\raga_ai\\data\\New Patient Intake Form.pdf"  # your intake form filename

def interactive_collect_greeting():
    print("Welcome! Please provide your details.")
    while True:
        name = input("Full name: ").strip()
        dob = input("DOB (dd/mm/yyyy): ").strip()
        ok, msg = validate_dob(dob)
        if not ok:
            print("Invalid DOB:", msg); continue
        mobile = input("Mobile (10 digits): ").strip()
        ok, msg = validate_mobile(mobile)
        if not ok:
            print("Invalid mobile:", msg); continue
        email = input("Email (must end with @gmail.com): ").strip()
        ok, msg = validate_gmail(email)
        if not ok:
            print("Invalid email:", msg); continue
        print("Collected:", name, dob, mobile, email)
        confirm = input("Is this correct? (y/n): ").lower()
        if confirm == "y":
            return {"name": name, "dob": dob, "mobile": mobile, "email": email}

def lookup_patient(details):
    df = pd.read_csv(os.path.join(DATA_DIR,"patients.csv"), dtype=str)
    matched = df[(df['dob']==details['dob']) & ((df['mobile']==details['mobile']) | (df['email']==details['email']))]
    if not matched.empty:
        row = matched.iloc[0].to_dict()
        return {"found": True, "patient_id": row['patient_id'], "is_new": False, "row": row}
    else:
        return {"found": False, "is_new": True}

def propose_next_slot(is_new):
    duration = 60 if is_new else 30
    found = calendar.find_next_available_slot(duration_minutes=duration)
    if not found:
        return None
    doc_id, slot = found
    return {"doc_id": doc_id, "slot": slot, "duration": duration}

def main_flow():
    # generate dummy data if not present
    if not os.path.exists(os.path.join(DATA_DIR,"patients.csv")):
        print("Generating dummy data...")
        generate_dummy_data.create_patients_csv()
        generate_dummy_data.create_doctor_schedule_excel()

    details = interactive_collect_greeting()
    lookup = lookup_patient(details)
    if lookup['found']:
        print("Returning patient:", lookup['patient_id'])
    else:
        print("New patient (will create temporary ID on confirm).")

    proposal = propose_next_slot(lookup['is_new'])
    if not proposal:
        print("No available slots found for the requested duration. Please try again later.")
        return
    print(f"We have an available slot: Doctor {proposal['doc_id']} at {proposal['slot']} for {proposal['duration']} minutes.")
    proceed = input("Would you like to confirm this appointment? (y/n): ").strip().lower()
    if proceed != "y":
        print("Okay — no appointment booked.")
        return

    # prepare patient id
    patient_id = lookup['patient_id'] if lookup['found'] else f"PNEW-{details['mobile']}-{int(datetime.now().timestamp())}"

    # Book the slot (this blocks consecutive slots for 60m automatically)
    ok = calendar.book_slot(proposal['doc_id'], proposal['slot'], patient_id, proposal['duration'])
    if not ok:
        print("Failed to book slot — please try again.")
        return
    print("Booked: True")

    # Attempt to send confirmation email (if SMTP configured)
    email_result = email_tool.send_confirmation_email(details['email'], details['name'], proposal['slot'], intake_form_pdf=INTAKE_PDF_PATH)
    if not email_result["sent"]:
        print("Confirmation email not sent:", email_result.get("reason"))
    else:
        print("Confirmation email sent successfully.")

    # export admin review for records
    admin_path = calendar.export_admin_review()
    print("Exported admin review to", admin_path)

if __name__ == "__main__":
    main_flow()
