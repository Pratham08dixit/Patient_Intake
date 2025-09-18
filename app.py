# app.py
import os
import uuid
from pathlib import Path
from datetime import datetime
import time

import pandas as pd
import streamlit as st

# import your existing modules (must match your project)
from tools import calendar, email as email_tool
from tools.validation import validate_mobile, validate_gmail
from data import generate

# -----------------------
# Paths & constants
# -----------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

PATIENTS_FILE = DATA_DIR / "patients.csv"
SCHEDULE_FILE = DATA_DIR / "doctor_schedules.xlsx"
APPOINTMENTS_FILE = OUTPUT_DIR / "appointments.xlsx"
INTAKE_PDF_PATH = BASE_DIR / "data//New Patient Intake Form.pdf"

DOCTORS = [
    ("D001", "Dr. A Kumar"),
    ("D002", "Dr. B Sharma"),
    ("D003", "Dr. C Rao"),
]
LOCATIONS = ["Clinic", "Main Hospital"]

# ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# -----------------------
# Generate dummy data only if missing
# -----------------------
if not PATIENTS_FILE.exists() or not SCHEDULE_FILE.exists():
    generate.create_patients_csv()
    generate.create_doctor_schedule_excel()

# load patients (we'll keep this DataFrame in memory and update it when saving new patient)
patients_df = pd.read_csv(PATIENTS_FILE, dtype=str)

# -----------------------
# Helpers
# -----------------------
def assign_session_uuid():
    if "session_uuid" not in st.session_state:
        st.session_state.session_uuid = str(uuid.uuid4())

def format_dob_from_select(day, month, year):
    try:
        d = int(day); m = int(month); y = int(year)
        dt = datetime(y, m, d)
        return dt.strftime("%d/%m/%Y"), True, ""
    except Exception:
        return None, False, "Invalid date combination."

def split_slots_by_location(slots):
    """
    Deterministic split for locations:
      - morning (<13:00) -> Clinic
      - afternoon (>=13:00) -> Main Hospital
    This avoids editing the schedule file.
    """
    clinic = []
    main = []
    for s in slots:
        try:
            t = datetime.strptime(s, "%d/%m/%Y %H:%M")
            if t.hour < 13:
                clinic.append(s)
            else:
                main.append(s)
        except Exception:
            # fallback round-robin
            if len(clinic) <= len(main):
                clinic.append(s)
            else:
                main.append(s)
    return {"Clinic": clinic, "Main Hospital": main}

def save_new_patient(patient_record):
    """Append or update a patient record in patients.csv (and in-memory patients_df)."""
    global patients_df
    expected_cols = ["patient_id","name","dob","mobile","email","insurance","carrier","member_id","group"]
    for c in expected_cols:
        if c not in patients_df.columns:
            patients_df[c] = ""
    pid = patient_record["patient_id"]
    if pid in list(patients_df.get("patient_id", [])):
        # update only the keys present
        for k,v in patient_record.items():
            patients_df.loc[patients_df["patient_id"] == pid, k] = v
    else:
        patients_df = pd.concat([patients_df, pd.DataFrame([patient_record])], ignore_index=True)
    patients_df.to_csv(PATIENTS_FILE, index=False)

def ensure_appointments_file():
    """Return a dataframe loaded for appointments; if not exist, create empty with columns."""
    if APPOINTMENTS_FILE.exists():
        df = pd.read_excel(APPOINTMENTS_FILE, dtype=str)
    else:
        cols = ["appointment_id","patient_id","name","dob","mobile","email","insurance","carrier","member_id","group",
                "doctor_id","doctor_name","location","slot","duration","created_at"]
        df = pd.DataFrame(columns=cols)
    return df

# -----------------------
# Streamlit UI
# -----------------------
st.set_page_config(page_title="Smart Appointment Scheduler", layout="centered")
st.title("🩺 Smart Appointment Scheduler")

assign_session_uuid()
st.sidebar.markdown("**Session ID:**")
st.sidebar.code(st.session_state.session_uuid)

# new appointment flow reset flag
if "new_appointment" not in st.session_state:
    st.session_state.new_appointment = False

if st.session_state.new_appointment:
    # clear appointment-specific keys (keep patient if you like; here we clear appointment-specific only)
    for k in ["selected_doctor","selected_doctor_name","selected_location","proposed_slot","appointment_booked"]:
        if k in st.session_state:
            del st.session_state[k]
    st.session_state.new_appointment = False
    st.rerun()

# -----------------------
# Step 1: Patient Info (with DOB selects)
# -----------------------
st.header("1) Patient details")

with st.form("patient_form", clear_on_submit=False):
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Full name", value=st.session_state.get("patient", {}).get("name", ""))
    with col2:
        mobile = st.text_input("Mobile (10 digits)", value=st.session_state.get("patient", {}).get("mobile", ""))
    st.markdown("**Date of Birth**")
    dcol1, dcol2, dcol3 = st.columns(3)
    with dcol1:
        day = st.selectbox("Day", [f"{i:02d}" for i in range(1, 32)], index=0)
    with dcol2:
        month = st.selectbox("Month", [f"{i:02d}" for i in range(1, 13)], index=0)
    with dcol3:
        years = [str(y) for y in range(1900, 2026)]
        year = st.selectbox("Year", years, index=len(years)-1)
    email = st.text_input("Email (must end with @gmail.com)", value=st.session_state.get("patient", {}).get("email", ""))
    submitted = st.form_submit_button("Validate & Continue")

if submitted:
    dob_str, ok_dob, dob_msg = format_dob_from_select(day, month, year)
    ok_mobile, mobile_msg = validate_mobile(mobile)
    ok_email, email_msg = validate_gmail(email)

    if not ok_dob:
        st.error(f"Invalid DOB: {dob_msg}"); st.stop()
    if not ok_mobile:
        st.error(f"Invalid mobile: {mobile_msg}"); st.stop()
    if not ok_email:
        st.error(f"Invalid email: {email_msg}"); st.stop()

    # reload patients csv to get the latest
    patients_df = pd.read_csv(PATIENTS_FILE, dtype=str)
    matched = patients_df[(patients_df["dob"] == dob_str) & ((patients_df["mobile"] == mobile) | (patients_df["email"] == email))]
    if not matched.empty:
        row = matched.iloc[0].to_dict()
        st.success(f"Returning patient found: {row.get('patient_id')}")
        st.session_state.patient = {
            "id": row.get("patient_id"),
            "name": row.get("name"),
            "dob": row.get("dob"),
            "mobile": row.get("mobile"),
            "email": row.get("email"),
            "is_new": False,
            "insurance": bool(row.get("insurance")) if row.get("insurance") not in [None, ""] else False,
            "carrier": row.get("carrier",""),
            "member_id": row.get("member_id",""),
            "group": row.get("group","")
        }
    else:
        # new patient until saved with insurance
        temp_pid = f"PNEW-{st.session_state.session_uuid[:8]}"
        st.info("New patient. Temporary ID assigned (saved permanently after insurance info).")
        st.session_state.patient = {
            "id": temp_pid,
            "name": name,
            "dob": dob_str,
            "mobile": mobile,
            "email": email,
            "is_new": True,
            "insurance": False,
            "carrier": "",
            "member_id": "",
            "group": ""
        }

# if patient not present, stop (needs patient to proceed)
if "patient" not in st.session_state:
    st.stop()

# -----------------------
# Step 2: Choose Doctor, Location & Date
# -----------------------
st.header("2) Choose doctor, location & date")

doctor_label = st.selectbox("Doctor", [f"{d[0]} - {d[1]}" for d in DOCTORS], index=0)
selected_doc = doctor_label.split(" ")[0]
doctor_name = doctor_label.split(" - ", 1)[1]

selected_location = st.radio("Location", LOCATIONS, index=0)
desired_date = st.date_input("Choose appointment date", value=datetime.today())
date_str = desired_date.strftime("%d/%m/%Y")

st.session_state.selected_doctor = selected_doc
st.session_state.selected_doctor_name = doctor_name
st.session_state.selected_location = selected_location

# -----------------------
# Step 3: Show slots for selected date & location
# -----------------------
st.header("3) Available slots")

raw_slots = calendar.get_available_slots(selected_doc, date_str)
if not raw_slots:
    st.warning(f"No slots exist in schedule for {selected_doc} on {date_str}.")
    slots_for_patient = []
else:
    splitted = split_slots_by_location(raw_slots)
    loc_list = splitted.get(selected_location, [])
    duration = 60 if st.session_state.patient["is_new"] else 30

    slots_for_patient = []
    for s in loc_list:
        dt = datetime.strptime(s, "%d/%m/%Y %H:%M")
        if duration == 30:
            slots_for_patient.append(s)
        else:
            # require next consecutive slot be present in loc_list
            # try:
            #     dt = datetime.strptime(s, "%d/%m/%Y %H:%M")
            #     next_s = (dt + pd.Timedelta(minutes=30)).strftime("%d/%m/%Y %H:%M")
            #     if next_s in loc_list:
            #         slots_for_patient.append(s)
            # except Exception:
            #     continue
            next_s = (dt + pd.Timedelta(minutes=30)).strftime("%d/%m/%Y %H:%M")
            if next_s in loc_list:
                slots_for_patient.append(s)

slots_for_patient = sorted(slots_for_patient, key=lambda s: datetime.strptime(s, "%d/%m/%Y %H:%M"))

if not slots_for_patient:
    st.warning(f"No available slots for {doctor_name} at {selected_location} on {date_str}.")
else:
    selected_slot = st.selectbox("Select an available slot", slots_for_patient)
    st.session_state.proposed_slot = selected_slot

    if st.button("Confirm this appointment"):
        patient = st.session_state.patient
        duration = 60 if patient["is_new"] else 30
        # book the slot (this updates doctor schedule excel and outputs appointments if calendar_tool does that)
        booked = calendar.book_slot(selected_doc, selected_slot, patient["id"], duration)
        if not booked:
            st.error("Failed to book slot. It may have been taken. Please try another slot.")
        else:
            st.success(f"✅ Appointment booked for {doctor_name} at {selected_location} on {selected_slot} "
            f"for {duration} minutes ({'New' if patient['is_new'] else 'Returning'} patient).")
            st.session_state.appointment_booked = True

            # build appointment record (store full patient info + appointment)
            appointment_id = f"APT-{int(time.time())}"
            record = {
                "appointment_id": appointment_id,
                "patient_id": patient["id"],
                "name": patient["name"],
                "dob": patient["dob"],
                "mobile": patient["mobile"],
                "email": patient["email"],
                "insurance": bool(patient.get("insurance", False)),
                "carrier": patient.get("carrier", ""),
                "member_id": patient.get("member_id", ""),
                "group": patient.get("group", ""),
                "doctor_id": selected_doc,
                "doctor_name": doctor_name,
                "location": selected_location,
                "slot": selected_slot,
                "duration": duration,
                "created_at": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            }

            # save to appointments.xlsx (append)
            appt_df = ensure_appointments_file()
            appt_df = pd.concat([appt_df, pd.DataFrame([record])], ignore_index=True)
            appt_df.to_excel(APPOINTMENTS_FILE, index=False)
            st.success("📄 Appointment exported to Excel with full patient details.")

            # send confirmation email only after booking (attach intake pdf if present)
            intake_path_str = str(INTAKE_PDF_PATH) if INTAKE_PDF_PATH.exists() else None
            try:
                email_res = email_tool.send_confirmation_email(patient["email"], patient["name"], selected_slot, intake_form_pdf=intake_path_str)
            except Exception as e:
                email_res = {"sent": False, "reason": str(e)}
            # normalize
            if isinstance(email_res, bool):
                email_res = {"sent": email_res, "reason": None}
            if email_res.get("sent"):
                st.success("📧 Confirmation email sent with intake form (if file exists).")
            else:
                st.warning(f"⚠️ Confirmation email was NOT sent. Reason: {email_res.get('reason')}")

            # update admin export (optional - your calendar_tool has this)
            try:
                calendar.export_admin_review()
            except Exception:
                pass

            # Step 4: Insurance input & save
            st.subheader("4) Insurance Information (optional)")
            with st.form("insurance_form"):
                carrier = st.selectbox("Carrier", ["Aetna", "BlueCross", "Cigna"])
                member_id = st.text_input("Member ID (alphanumeric)", value=patient.get("member_id",""))
                group = st.selectbox("Group", ["G1","G2","G3","G4","G5"], index=0)
                save_ins = st.form_submit_button("Save Insurance Info")

            if save_ins:
                if not member_id.strip():
                    st.error("Member ID cannot be empty.")
                else:
                    # update session patient
                    patient["insurance"] = True
                    patient["carrier"] = carrier
                    patient["member_id"] = member_id
                    patient["group"] = group

                    if patient.get("is_new"):
                        # persist new patient to patients.csv with insurance details
                        new_record = {
                            "patient_id": patient["id"],
                            "name": patient["name"],
                            "dob": patient["dob"],
                            "mobile": patient["mobile"],
                            "email": patient["email"],
                            "insurance": True,
                            "carrier": carrier,
                            "member_id": member_id,
                            "group": group
                        }
                        save_new_patient(new_record)
                        st.success("✅ New patient saved with insurance info.")
                    else:
                        # update existing patient row
                        df = pd.read_csv(PATIENTS_FILE, dtype=str)
                        pid = patient["id"]
                        if pid in list(df.get("patient_id", [])):
                            df.loc[df["patient_id"] == pid, ["insurance","carrier","member_id","group"]] = [True, carrier, member_id, group]
                            df.to_csv(PATIENTS_FILE, index=False)
                            st.success("✅ Insurance info updated for existing patient.")
                        else:
                            # fallback save
                            new_record = {
                                "patient_id": pid,
                                "name": patient["name"],
                                "dob": patient["dob"],
                                "mobile": patient["mobile"],
                                "email": patient["email"],
                                "insurance": True,
                                "carrier": carrier,
                                "member_id": member_id,
                                "group": group
                            }
                            save_new_patient(new_record)
                            st.success("✅ Patient saved (fallback).")

                    # final success & option to book another appointment
                    st.balloons()
                    st.success("Appointment completed successfully ✅")
                    if st.button("Book another appointment"):
                        st.session_state.new_appointment = True
                        st.rerun()

# -----------------------
# If appointment already booked in session show summary and option to book another
# -----------------------
if st.session_state.get("appointment_booked"):
    st.header("Appointment Summary")
    p = st.session_state.patient
    st.write("Patient:", p.get("name"))
    st.write("Patient ID:", p.get("id"))
    st.write("Doctor:", st.session_state.get("selected_doctor_name"))
    st.write("Location:", st.session_state.get("selected_location"))
    st.write("Slot:", st.session_state.get("proposed_slot"))
    st.write("Email:", p.get("email"))
    if st.button("Book another appointment"):
        st.session_state.new_appointment = True
        st.rerun()
