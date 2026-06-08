"""
Mock Client Data Generator
Author: Boyinapalli Phani Shankar

Generates 520 mock client records for testing the KYC validation tool.
Intentionally injects specific errors and edge cases to demonstrate all
nine validation rules.

Run once before running main.py:
    python generate_mock_data.py
"""
import random
import string
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _rand_date(start_year: int = 1960, end_year: int = 2002) -> str:
    start = date(start_year, 1, 1)
    delta = date(end_year, 12, 31) - start
    return (start + timedelta(days=random.randint(0, delta.days))).strftime("%Y-%m-%d")


def _rand_passport() -> str:
    return (
        random.choice(string.ascii_uppercase)
        + "".join(random.choices(string.digits, k=7))
    )


def _rand_national_id() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=10))


def _rand_aadhaar() -> str:
    return "".join(random.choices(string.digits, k=12))


def _rand_pan() -> str:
    return (
        "".join(random.choices(string.ascii_uppercase, k=5))
        + "".join(random.choices(string.digits, k=4))
        + random.choice(string.ascii_uppercase)
    )


def _rand_email(name: str) -> str:
    domain = random.choice(["gmail.com", "yahoo.com", "outlook.com", "corp.in"])
    slug = name.lower().replace(" ", ".").replace("'", "")[:14]
    return f"{slug}@{domain}"


# ---------------------------------------------------------------------------
# Data tables
# ---------------------------------------------------------------------------

FIRST_NAMES = [
    "Arjun", "Priya", "Ravi", "Sunita", "Mohammed", "Fatima",
    "David", "Sarah", "Wei", "Aisha", "Carlos", "Maria",
    "James", "Emma", "Yuki", "Chen", "Ali", "Zara",
    "Vikram", "Neha", "Samuel", "Amara", "Hiroshi", "Layla",
]
LAST_NAMES = [
    "Sharma", "Patel", "Kumar", "Singh", "Khan", "Ahmed",
    "Williams", "Johnson", "Brown", "Davis", "Wilson", "Taylor",
    "Anderson", "Thomas", "Jackson", "White", "Harris", "Martin",
]
NATIONALITIES = [
    "Indian", "British", "American", "UAE", "Singaporean",
    "German", "French", "Australian", "Canadian", "Japanese",
]
STREETS = ["MG Road", "Park Ave", "Main St", "Banjara Hills", "Baker St",
           "Victoria Rd", "Linking Rd", "Jubilee Hills", "Anna Salai"]
ID_TYPES = ["PASSPORT", "NATIONAL_ID", "AADHAAR", "PAN"]

_ID_GENERATORS = {
    "PASSPORT":    _rand_passport,
    "NATIONAL_ID": _rand_national_id,
    "AADHAAR":     _rand_aadhaar,
    "PAN":         _rand_pan,
}


# ---------------------------------------------------------------------------
# Record generator
# ---------------------------------------------------------------------------

def _make_record(i: int) -> dict:
    first = random.choice(FIRST_NAMES)
    last  = random.choice(LAST_NAMES)
    name  = f"{first} {last}"
    nat   = random.choice(NATIONALITIES)
    id_t  = random.choice(ID_TYPES)
    return {
        "client_id":      f"CLT{i:05d}",
        "full_name":       name,
        "date_of_birth":  _rand_date(),
        "nationality":     nat,
        "id_type":         id_t,
        "id_number":       _ID_GENERATORS[id_t](),
        "address":        (
            f"{random.randint(1, 999)} "
            f"{random.choice(STREETS)}, {nat}"
        ),
        "email":           _rand_email(name),
        "phone":          f"+91 {random.randint(6_000_000_000, 9_999_999_999)}",
    }


def generate(n: int = 520) -> pd.DataFrame:
    records = [_make_record(i) for i in range(1, n + 1)]

    # ---------------------------------------------------------------
    # Inject error cases (indices are 0-based)
    # ---------------------------------------------------------------

    # 1. Missing required fields
    records[5]["email"]          = ""    # row 6  — missing email
    records[10]["id_number"]     = ""    # row 11 — missing ID
    records[15]["date_of_birth"] = ""    # row 16 — missing DOB
    records[20]["address"]       = ""    # row 21 — missing address
    records[25]["phone"]         = ""    # row 26 — missing phone

    # 2. Invalid ID format
    records[30]["id_number"] = "BADFORMAT!!"          # row 31
    records[35]["id_number"] = "123"                  # row 36 — too short
    records[40]["id_type"]   = "PASSPORT"
    records[40]["id_number"] = "bad"                  # row 41 — lowercase / too short

    # 3. Invalid email
    records[50]["email"] = "not-an-email"             # row 51
    records[55]["email"] = "missing@"                 # row 56

    # 4. Invalid DOB format
    records[60]["date_of_birth"] = "15/06/1990"       # row 61 — wrong separator
    records[65]["date_of_birth"] = "June 1990"        # row 66 — free text

    # 5. Invalid phone
    records[75]["phone"] = "CALL ME"                  # row 76

    # 6. Watchlist name matches
    records[70]["full_name"] = "John Doe"             # row 71 — watchlist
    records[71]["full_name"] = "Jane Doe"             # row 72 — watchlist

    # 7. Watchlist ID matches
    records[80]["id_number"] = "WL000001"             # row 81
    records[81]["id_number"] = "WL000002"             # row 82

    # 8. Duplicate ID number
    records[90]["id_number"] = records[24]["id_number"]   # row 91 — dupe of row 25

    # 9. Duplicate client (same name + DOB)
    records[95]["full_name"]      = records[12]["full_name"]
    records[95]["date_of_birth"]  = records[12]["date_of_birth"]   # row 96 — dupe of row 13

    return pd.DataFrame(records)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    out = Path("data/mock_clients.csv")
    out.parent.mkdir(exist_ok=True)
    df = generate()
    df.to_csv(out, index=False)
    print(f"Generated {len(df)} mock client records -> {out}")
    print(f"Sample (first 3 rows):")
    print(df.head(3).to_string(index=False))
