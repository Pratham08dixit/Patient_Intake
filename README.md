
# Patient Intake System

This project streamlines the patient intake process for healthcare providers, automating appointment scheduling, patient lookup, insurance verification, and reminders.

## Features

- **Automated Appointment Scheduling:** Uses doctor schedules and patient data to suggest optimal appointment slots.
- **Patient Lookup:** Quickly search and retrieve patient information from CSV files.
- **Insurance Verification:** Validates patient insurance details.
- **Email & Calendar Integration:** Sends appointment confirmations and reminders via email and calendar invites.
- **Smart Scheduling:** Optimizes doctor schedules for efficiency.

## Project Structure

```
agents/           # Agent setup scripts
data/             # Patient data, doctor schedules, and intake forms
prompt/           # Text prompts for agent responses
tools/            # Utility modules (calendar, email, reminder, validation)
app.py            # streamlit frontend 
main.py           # fastapi backend
requirements.txt  # Python dependencies
README.md         # Project documentation
```

## Getting Started


1. **Install Dependencies**
   ```
   pip install -r requirements.txt
   ```

2. **Start the Backend (FastAPI)**
   ```
   uvicorn main:app --reload
   ```

3. **Start the Frontend (Streamlit)**
   ```
   streamlit run app.py
   ```

Access the Streamlit app in your browser after both backend and frontend are running.

## Data Files

- `patients.csv`: Patient records
- `doctor_schedules.xlsx`: Doctor availability
- `New Patient Intake Form.pdf`: Sample intake form

## Modules

- `calendar.py`: Calendar management
- `email.py`: Email notifications
- `reminder.py`: Appointment reminders
- `validation.py`: Data validation

## Usage

- Customize prompts in the `prompt/` folder for tailored agent responses.
- Update patient and doctor data in the `data/` folder as needed.
