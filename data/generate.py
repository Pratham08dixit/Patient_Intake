# data/generate_dummy_data.py
import pandas as pd
import random
from faker import Faker
from datetime import datetime, timedelta
import openpyxl

fake = Faker()
Faker.seed(42)
random.seed(42)

def gen_patient(i):
    name = fake.name()
    # dd/mm/yyyy format (age 18-80)
    dob = (datetime.now() - timedelta(days=random.randint(18*365, 80*365))).strftime("%d/%m/%Y")
    mobile = "".join([str(random.randint(0,9)) for _ in range(10)])
    # ensure gmail only
    email = name.split()[0].lower() + f"{i}" + "@gmail.com"
    insurance = random.choice([True, False])
    carrier = fake.company() if insurance else ""
    member_id = fake.bothify(text='??#######') if insurance else ""
    return {"patient_id": f"P{i:03d}", "name": name, "dob": dob, "mobile": mobile, "email": email,
            "insurance": insurance, "carrier": carrier, "member_id": member_id}

def create_patients_csv(n=50, out_path="data/patients.csv"):
    patients = [gen_patient(i+1) for i in range(n)]
    df = pd.DataFrame(patients)
    df.to_csv(out_path, index=False)
    print(f"Saved {n} patients to {out_path}")

def create_doctor_schedule_excel(out_path="data/doctor_schedules.xlsx"):
    # Simple schedule for 3 doctors for the next 14 days
    doctors = [
        {"doc_id":"D001","name":"Dr. A Kumar"},
        {"doc_id":"D002","name":"Dr. B Sharma"},
        {"doc_id":"D003","name":"Dr. C Rao"},
    ]
    start_date = datetime.now().date()
    dates = [start_date + timedelta(days=i) for i in range(14)]
    rows=[]
    for doc in doctors:
        for date in dates:
            # working hours 09:00 to 17:00 in 30-min slots
            start_time = datetime.combine(date, datetime.strptime("09:00","%H:%M").time())
            slots = []
            cur = start_time
            while cur.time() < datetime.strptime("17:00","%H:%M").time():
                slots.append(cur.strftime("%d/%m/%Y %H:%M"))
                cur = cur + timedelta(minutes=30)
            row = {
                "doc_id": doc["doc_id"],
                "doc_name": doc["name"],
                "date": date.strftime("%d/%m/%Y"),
                "available_slots": ";".join(slots)
            }
            rows.append(row)
    df = pd.DataFrame(rows)
    df.to_excel(out_path, index=False)
    print(f"Saved doctor schedules to {out_path}")

if __name__ == "__main__":
    create_patients_csv()
    create_doctor_schedule_excel()
