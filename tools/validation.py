# tools/validation.py
import re
from datetime import datetime
from email_validator import validate_email, EmailNotValidError

DOB_REGEX = re.compile(r"^(0[1-9]|[12][0-9]|3[01])/(0[1-9]|1[0-2])/[0-9]{4}$")
MOBILE_REGEX = re.compile(r"^\d{10}$")
GMAIL_REGEX = re.compile(r"^[^@]+@gmail\.com$")

def validate_dob(dob_str):
    if not DOB_REGEX.match(dob_str):
        return False, "DOB must be in dd/mm/yyyy format"
    try:
        dt = datetime.strptime(dob_str, "%d/%m/%Y")
        # optional: enforce reasonable age range
        if dt > datetime.now():
            return False, "DOB cannot be in future"
        return True, ""
    except Exception as e:
        return False, str(e)

def validate_mobile(mobile):
    if not MOBILE_REGEX.match(mobile):
        return False, "Mobile must be exactly 10 digits"
    return True, ""

def validate_gmail(email):
    if not GMAIL_REGEX.match(email.lower()):
        return False, "Email must be a valid gmail address (ending with @gmail.com)"
    try:
        # optional deeper validation
        validate_email(email)
        return True, ""
    except EmailNotValidError as e:
        return False, str(e)
