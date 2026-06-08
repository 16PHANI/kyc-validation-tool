"""
KYC Compliance Validation Rules
Author: Boyinapalli Phani Shankar
Configurable compliance rules for client onboarding data validation.
"""
import re

# ---------------------------------------------------------------------------
# Required fields — every client record must have all of these non-empty
# ---------------------------------------------------------------------------
REQUIRED_FIELDS = [
    "client_id",
    "full_name",
    "date_of_birth",
    "nationality",
    "id_type",
    "id_number",
    "address",
    "email",
    "phone",
]

# ---------------------------------------------------------------------------
# Mock watchlist — in production this connects to OFAC / UN / local AML list
# ---------------------------------------------------------------------------
MOCK_WATCHLIST_NAMES = {
    "john doe",
    "jane doe",
    "test user",
    "sample client",
    "lorem ipsum",
    "anonymous user",
}

MOCK_WATCHLIST_IDS = {
    "WL000001",
    "WL000002",
    "WL999999",
}

# ---------------------------------------------------------------------------
# ID format patterns by document type (regex)
# ---------------------------------------------------------------------------
ID_PATTERNS = {
    "PASSPORT":    re.compile(r"^[A-Z]{1,2}[0-9]{6,9}$"),
    "NATIONAL_ID": re.compile(r"^[A-Z0-9]{8,12}$"),
    "AADHAAR":     re.compile(r"^[0-9]{12}$"),
    "PAN":         re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$"),
}

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
PHONE_PATTERN = re.compile(r"^\+?[0-9][\d\s\-]{6,14}$")
DOB_PATTERN   = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# ---------------------------------------------------------------------------
# Severity levels
# ---------------------------------------------------------------------------
SEVERITY = {
    "HIGH":   "HIGH",
    "MEDIUM": "MEDIUM",
    "LOW":    "LOW",
}

# ---------------------------------------------------------------------------
# Remediation notes — one per issue type
# ---------------------------------------------------------------------------
REMEDIATION_NOTES = {
    "MISSING_REQUIRED_FIELD": (
        "Obtain missing field from client during onboarding interview. "
        "Record cannot proceed to approval until resolved."
    ),
    "INVALID_ID_FORMAT": (
        "Request original ID document and re-verify; re-enter ID number "
        "exactly as it appears on the document."
    ),
    "WATCHLIST_NAME_MATCH": (
        "Escalate to Compliance Officer for Enhanced Due Diligence (EDD). "
        "Do not approve onboarding without written sign-off."
    ),
    "WATCHLIST_ID_MATCH": (
        "IMMEDIATE ESCALATION required to Compliance and Legal team. "
        "Freeze onboarding pending investigation."
    ),
    "DUPLICATE_ID": (
        "Investigate duplicate ID number — possible identity fraud or data "
        "entry error. Cross-reference with original submission date."
    ),
    "DUPLICATE_CLIENT": (
        "Review for duplicate client record. Merge or reject based on "
        "onboarding date and source system."
    ),
    "INVALID_EMAIL": (
        "Request a valid email address from the client. "
        "Required for regulatory correspondence."
    ),
    "INVALID_PHONE": (
        "Request a valid international phone number from the client. "
        "Format: +CC XXXXXXXXXX."
    ),
    "INVALID_DOB": (
        "Request valid date of birth in YYYY-MM-DD format. "
        "Verify against identity document."
    ),
}
