# tools/calendar_tool.py
import pandas as pd
from datetime import datetime, timedelta
import os

SCHEDULE_XLSX = "data/doctor_schedules.xlsx"
APPT_OUTPUT = "outputs/appointments.xlsx"

def load_schedules():
    return pd.read_excel(SCHEDULE_XLSX, dtype=str)

def save_schedules(df):
    df.to_excel(SCHEDULE_XLSX, index=False)

def get_available_slots(doc_id, date_str):
    df = load_schedules()
    row = df[(df['doc_id']==doc_id) & (df['date']==date_str)]
    if row.empty:
        return []
    slots = row.iloc[0]['available_slots']
    if pd.isna(slots) or slots.strip()=="":
        return []
    return slots.split(";")

def find_next_available_slot(duration_minutes=30):
    """
    Search through doctor_schedules.xlsx for the earliest slot that can accommodate duration_minutes.
    duration_minutes: 30 or 60
    Returns tuple (doc_id, slot_str) where slot_str is 'dd/mm/YYYY HH:MM'. If not found, returns None.
    """
    df = load_schedules()
    # iterate over rows in ascending date/time order
    # each row has available_slots semicolon-separated
    # parse slots into datetime for sort
    candidates = []
    for _, row in df.iterrows():
        doc_id = row['doc_id']
        slots_field = row.get('available_slots', "")
        if pd.isna(slots_field) or not slots_field:
            continue
        slots = slots_field.split(";")
        for s in slots:
            try:
                dt = datetime.strptime(s, "%d/%m/%Y %H:%M")
                candidates.append((dt, doc_id, s))
            except Exception:
                continue
    # sort by datetime
    candidates.sort(key=lambda x: x[0])
    # now for each candidate, check if it can accommodate duration
    for dt, doc_id, s in candidates:
        if duration_minutes == 30:
            return (doc_id, s)
        elif duration_minutes == 60:
            # need to check that the next 30-min slot (dt + 30m) is also present for same doc_id on same date row
            next_dt = dt + timedelta(minutes=30)
            next_slot_str = next_dt.strftime("%d/%m/%Y %H:%M")
            slots = get_available_slots(doc_id, dt.strftime("%d/%m/%Y"))
            if next_slot_str in slots:
                # return the first slot (we will remove both when booking)
                return (doc_id, s)
    return None

def book_slot(doc_id, slot_str, patient_id, duration_minutes=30):
    """Book a slot. For 60m, removes two consecutive 30-min slots."""
    # Save appointment record
    appt = {
        "appointment_id": f"A{int(pd.Timestamp.now().timestamp())}",
        "doc_id": doc_id,
        "slot": slot_str,
        "patient_id": patient_id,
        "duration": duration_minutes,
        "created_at": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    }
    if not os.path.exists("outputs"):
        os.makedirs("outputs")
    if os.path.exists(APPT_OUTPUT):
        appt_df = pd.read_excel(APPT_OUTPUT)
        appt_df = pd.concat([appt_df, pd.DataFrame([appt])], ignore_index=True)
    else:
        appt_df = pd.DataFrame([appt])
    appt_df.to_excel(APPT_OUTPUT, index=False)


    # Remove the slot(s) from schedules
    df = load_schedules()
    # find the row index for this doc_id and date
    date_part = slot_str.split(" ")[0]
    idx = df[(df['doc_id']==doc_id) & (df['date']==date_part)].index
    if len(idx)==0:
        return True  # appointment saved but couldn't find schedule row to update
    i = idx[0]
    slots = df.at[i,'available_slots'].split(";") if not pd.isna(df.at[i,'available_slots']) else []
    # Remove the primary slot
    if slot_str in slots:
        slots.remove(slot_str)
    # If duration 60, also remove the next consecutive slot
    if duration_minutes == 60:
        try:
            dt = datetime.strptime(slot_str, "%d/%m/%Y %H:%M")
            next_slot = (dt + timedelta(minutes=30)).strftime("%d/%m/%Y %H:%M")
            if next_slot in slots:
                slots.remove(next_slot)
        except Exception:
            pass
    df.at[i,'available_slots'] = ";".join(slots)
    save_schedules(df)
    return True

def is_slot_available(doc_id, slot_str):
    slots = get_available_slots(doc_id, slot_str.split(" ")[0])
    return slot_str in slots

def export_admin_review(out_path="outputs/appointments_for_admin.xlsx"):
    if os.path.exists(APPT_OUTPUT):
        df = pd.read_excel(APPT_OUTPUT)
    else:
        df = pd.DataFrame(columns=["appointment_id","doc_id","slot","patient_id","duration","created_at"])
    df.to_excel(out_path, index=False)
    return out_path
