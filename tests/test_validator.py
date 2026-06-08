"""
Unit tests for KYC Client Data Validator
Author: Boyinapalli Phani Shankar

Run:
    pytest tests/ -v
    pytest tests/ -v --tb=short     # compact tracebacks
    pytest tests/ -v -k "watchlist" # run only watchlist tests
"""
import tempfile
from pathlib import Path

import pandas as pd
import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.validator import KYCValidator


# ─────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────

def _validate(records: list) -> dict:
    """Write records to a temp CSV and run the full validator pipeline."""
    df = pd.DataFrame(records)
    with tempfile.NamedTemporaryFile(
        suffix=".csv", delete=False, mode="w", encoding="utf-8"
    ) as f:
        df.to_csv(f, index=False)
        tmp = Path(f.name)
    result = KYCValidator().validate_file(tmp)
    tmp.unlink(missing_ok=True)
    return result


def _clean(**overrides) -> dict:
    """Return a fully valid client record; override any field for targeted testing."""
    base = {
        "client_id":     "CLT00001",
        "full_name":     "Arjun Sharma",
        "date_of_birth": "1990-01-15",
        "nationality":   "Indian",
        "id_type":       "PASSPORT",
        "id_number":     "A1234567",
        "address":       "123 MG Road, Mumbai",
        "email":         "arjun.sharma@gmail.com",
        "phone":         "+91 9876543210",
    }
    base.update(overrides)
    return base


# ─────────────────────────────────────────────────────────
# 1. Clean / passing records
# ─────────────────────────────────────────────────────────

class TestCleanRecords:

    def test_single_clean_record_passes(self):
        r = _validate([_clean()])
        assert r["total"] == 1
        assert r["passed"] == 1
        assert r["flagged"] == 0

    def test_ten_clean_records_all_pass(self):
        records = [
            _clean(client_id=f"CLT{i:05d}", full_name=f"Client{i} Test", id_number=f"A{i:07d}")
            for i in range(10)
        ]
        r = _validate(records)
        assert r["passed"] == 10
        assert r["flagged"] == 0


# ─────────────────────────────────────────────────────────
# 2. Missing required fields  →  HIGH severity
# ─────────────────────────────────────────────────────────

class TestMissingRequiredFields:

    @pytest.mark.parametrize("field", [
        "client_id", "full_name", "date_of_birth", "nationality",
        "id_type", "id_number", "address", "email", "phone",
    ])
    def test_missing_field_flagged_high(self, field):
        r = _validate([_clean(**{field: ""})])
        assert r["flagged"] == 1, f"Expected flagged=1 when '{field}' is empty"
        assert r["severity_counts"]["HIGH"] >= 1


# ─────────────────────────────────────────────────────────
# 3. ID format validation  →  HIGH severity
# ─────────────────────────────────────────────────────────

class TestIDFormat:

    @pytest.mark.parametrize("id_type,bad_id", [
        ("PASSPORT",    "lowercase1"),     # must be uppercase
        ("PASSPORT",    "12345678"),        # no leading letter
        ("AADHAAR",     "12345678"),        # 8 digits — needs exactly 12
        ("AADHAAR",     "ABCD12345678"),    # letters not allowed
        ("PAN",         "ABCDE1234"),       # missing trailing letter
        ("PAN",         "abc123456A"),      # lowercase
        ("NATIONAL_ID", "SHORT"),           # only 5 chars — needs 8–12
    ])
    def test_invalid_id_flagged_high(self, id_type, bad_id):
        r = _validate([_clean(id_type=id_type, id_number=bad_id)])
        assert r["flagged"] == 1
        assert r["severity_counts"]["HIGH"] >= 1

    @pytest.mark.parametrize("id_type,good_id", [
        ("PASSPORT",    "A1234567"),
        ("PASSPORT",    "AB1234567"),
        ("AADHAAR",     "276804025016"),
        ("PAN",         "ABCDE1234F"),
        ("NATIONAL_ID", "ABC1234567"),
    ])
    def test_valid_id_passes(self, id_type, good_id):
        r = _validate([_clean(id_type=id_type, id_number=good_id)])
        assert r["passed"] == 1, f"Expected PASSED for {id_type}: {good_id}"


# ─────────────────────────────────────────────────────────
# 4. Watchlist screening  →  HIGH severity
# ─────────────────────────────────────────────────────────

class TestWatchlistScreening:

    def test_watchlist_name_flagged_high(self):
        r = _validate([_clean(full_name="John Doe")])
        assert r["flagged"] == 1
        assert r["severity_counts"]["HIGH"] >= 1
        issue_types = r["flagged_records"].iloc[0]["issue_types"]
        assert "WATCHLIST_NAME_MATCH" in issue_types

    def test_watchlist_name_case_insensitive(self):
        """Watchlist check must be case-insensitive."""
        r = _validate([_clean(full_name="JOHN DOE")])
        assert r["flagged"] == 1

    def test_watchlist_id_flagged_high(self):
        r = _validate([_clean(id_type="NATIONAL_ID", id_number="WL000001")])
        assert r["flagged"] == 1
        assert r["severity_counts"]["HIGH"] >= 1
        issue_types = r["flagged_records"].iloc[0]["issue_types"]
        assert "WATCHLIST_ID_MATCH" in issue_types

    def test_non_watchlist_record_passes(self):
        r = _validate([_clean(full_name="Arjun Sharma")])
        assert r["passed"] == 1


# ─────────────────────────────────────────────────────────
# 5. Date of birth format  →  MEDIUM severity
# ─────────────────────────────────────────────────────────

class TestDOBFormat:

    @pytest.mark.parametrize("bad_dob", [
        "15/06/1990",   # DD/MM/YYYY — wrong separator
        "June 1990",    # free text
        "90-01-15",     # 2-digit year
        "01-15-1990",   # US format MM-DD-YYYY
    ])
    def test_invalid_dob_flagged(self, bad_dob):
        r = _validate([_clean(date_of_birth=bad_dob)])
        assert r["flagged"] == 1, f"Expected flagged for DOB: {bad_dob!r}"

    def test_valid_dob_passes(self):
        r = _validate([_clean(date_of_birth="1992-07-22")])
        assert r["passed"] == 1


# ─────────────────────────────────────────────────────────
# 6. Email format  →  LOW severity
# ─────────────────────────────────────────────────────────

class TestEmailFormat:

    @pytest.mark.parametrize("bad_email", [
        "notanemail",
        "missing@",
        "@nodomain.com",
    ])
    def test_invalid_email_flagged_low(self, bad_email):
        r = _validate([_clean(email=bad_email)])
        assert r["flagged"] == 1
        assert r["severity_counts"]["LOW"] >= 1

    def test_valid_email_with_plus_passes(self):
        r = _validate([_clean(email="user+tag@company.co.in")])
        assert r["passed"] == 1


# ─────────────────────────────────────────────────────────
# 7. Phone format  →  LOW severity
# ─────────────────────────────────────────────────────────

class TestPhoneFormat:

    @pytest.mark.parametrize("bad_phone", [
        "CALL ME",
        "not-a-number",
        "123",          # too short
    ])
    def test_invalid_phone_flagged_low(self, bad_phone):
        r = _validate([_clean(phone=bad_phone)])
        assert r["flagged"] == 1
        assert r["severity_counts"]["LOW"] >= 1


# ─────────────────────────────────────────────────────────
# 8. Duplicate detection (cross-record)
# ─────────────────────────────────────────────────────────

class TestDuplicateDetection:

    def test_duplicate_id_flagged_high(self):
        rec1 = _clean(client_id="CLT00001", id_type="PASSPORT", id_number="A1234567")
        rec2 = _clean(client_id="CLT00002", id_type="PASSPORT", id_number="A1234567")
        r = _validate([rec1, rec2])
        assert r["flagged"] >= 1
        all_issue_types = " ".join(r["flagged_records"]["issue_types"].tolist())
        assert "DUPLICATE_ID" in all_issue_types

    def test_duplicate_client_flagged_medium(self):
        """Same full_name + date_of_birth on two different client IDs → DUPLICATE_CLIENT."""
        rec1 = _clean(client_id="CLT00001", full_name="Priya Patel",
                      date_of_birth="1988-03-12", id_number="A1234567")
        rec2 = _clean(client_id="CLT00002", full_name="Priya Patel",
                      date_of_birth="1988-03-12", id_number="B9876543")
        r = _validate([rec1, rec2])
        assert r["flagged"] >= 1
        all_issue_types = " ".join(r["flagged_records"]["issue_types"].tolist())
        assert "DUPLICATE_CLIENT" in all_issue_types

    def test_unique_records_no_false_duplicate_flags(self):
        """5 records with distinct IDs and distinct name+DOB — no duplicate flags."""
        names = ["Arjun Sharma", "Priya Patel", "Ravi Kumar", "Sunita Singh", "James Brown"]
        records = [
            _clean(client_id=f"CLT{i:05d}", full_name=names[i], id_number=f"A{i:07d}")
            for i in range(5)
        ]
        r = _validate(records)
        if r["flagged"] > 0:
            for _, row in r["flagged_records"].iterrows():
                assert "DUPLICATE" not in row["issue_types"]


# ─────────────────────────────────────────────────────────
# 9. Severity escalation
# ─────────────────────────────────────────────────────────

class TestSeverityEscalation:

    def test_multiple_issues_take_highest_severity(self):
        """Watchlist name (HIGH) + invalid email (LOW) → overall severity must be HIGH."""
        r = _validate([_clean(full_name="John Doe", email="bad-email")])
        assert r["severity_counts"]["HIGH"] >= 1
        row_sev = r["flagged_records"].iloc[0]["severity"]
        assert row_sev == "HIGH"

    def test_medium_and_low_issues_take_medium(self):
        """Invalid DOB (MEDIUM) + invalid phone (LOW) → overall severity must be MEDIUM."""
        r = _validate([_clean(date_of_birth="15/06/1990", phone="CALL ME")])
        assert r["flagged"] == 1
        row_sev = r["flagged_records"].iloc[0]["severity"]
        assert row_sev == "MEDIUM"


# ─────────────────────────────────────────────────────────
# 10. Integration — full mock dataset
# ─────────────────────────────────────────────────────────

class TestIntegration:

    def test_mock_data_produces_exact_counts(self):
        """
        Run the complete 520-record mock dataset and assert the known
        exception counts that result from the injected errors.
        """
        from generate_mock_data import generate
        df = generate()
        with tempfile.NamedTemporaryFile(
            suffix=".csv", delete=False, mode="w", encoding="utf-8"
        ) as f:
            df.to_csv(f, index=False)
            tmp = Path(f.name)
        r = KYCValidator().validate_file(tmp)
        tmp.unlink(missing_ok=True)

        assert r["total"]   == 520
        assert r["passed"]  == 501
        assert r["flagged"] == 19
        assert r["severity_counts"]["HIGH"]   == 13
        assert r["severity_counts"]["MEDIUM"] == 3
        assert r["severity_counts"]["LOW"]    == 3
