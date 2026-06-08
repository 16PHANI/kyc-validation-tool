"""
KYC Client Data Validator
Author: Boyinapalli Phani Shankar

Core validation logic — validates each client record against configurable
compliance rules and classifies exceptions by severity.
"""
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List

from .rules import (
    REQUIRED_FIELDS,
    MOCK_WATCHLIST_NAMES,
    MOCK_WATCHLIST_IDS,
    ID_PATTERNS,
    EMAIL_PATTERN,
    PHONE_PATTERN,
    DOB_PATTERN,
    SEVERITY,
    REMEDIATION_NOTES,
)


class KYCValidator:
    """
    Validates client onboarding records against KYC compliance rules.

    Checks performed (per record):
      1. Required field completeness
      2. Date of birth format (YYYY-MM-DD)
      3. ID format verification (by document type)
      4. Email format validation
      5. Phone format validation
      6. Watchlist name match
      7. Watchlist ID match

    Checks performed (cross-record):
      8. Duplicate ID number detection
      9. Duplicate client detection (same name + DOB)
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def validate_file(self, filepath: Path) -> Dict[str, Any]:
        """Load CSV, validate every record, return structured result dict."""
        df = pd.read_csv(filepath, dtype=str).fillna("")
        records = df.to_dict("records")

        validated: List[Dict] = [
            self._validate_record(rec, idx + 1)
            for idx, rec in enumerate(records)
        ]

        # Cross-record duplicate detection
        validated = self._detect_duplicates(validated)

        df_out = pd.DataFrame(validated)
        flagged_df = df_out[df_out["overall_status"] == "FLAGGED"].copy()
        passed_df  = df_out[df_out["overall_status"] == "PASSED"].copy()

        severity_counts = {
            "HIGH":   int((flagged_df["severity"] == "HIGH").sum()),
            "MEDIUM": int((flagged_df["severity"] == "MEDIUM").sum()),
            "LOW":    int((flagged_df["severity"] == "LOW").sum()),
        }

        return {
            "total":           len(validated),
            "passed":          len(passed_df),
            "flagged":         len(flagged_df),
            "severity_counts": severity_counts,
            "all_records":     df_out,
            "flagged_records": flagged_df,
            "passed_records":  passed_df,
        }

    # ------------------------------------------------------------------
    # Per-record validation
    # ------------------------------------------------------------------

    def _validate_record(self, record: Dict, row_num: int) -> Dict:
        issues: List[Dict] = []

        def add_issue(issue_type: str, field: str, sev: str) -> None:
            issues.append({
                "issue_type": issue_type,
                "field":      field,
                "severity":   sev,
                "note":       REMEDIATION_NOTES[issue_type],
            })

        # 1. Required field completeness
        for field in REQUIRED_FIELDS:
            if not record.get(field, "").strip():
                add_issue("MISSING_REQUIRED_FIELD", field, SEVERITY["HIGH"])

        # 2. Date of birth format
        dob = record.get("date_of_birth", "").strip()
        if dob and not DOB_PATTERN.match(dob):
            add_issue("INVALID_DOB", "date_of_birth", SEVERITY["MEDIUM"])

        # 3. ID format verification
        id_type   = record.get("id_type", "").strip().upper()
        id_number = record.get("id_number", "").strip().upper()
        if id_type and id_number and id_type in ID_PATTERNS:
            if not ID_PATTERNS[id_type].match(id_number):
                add_issue("INVALID_ID_FORMAT", "id_number", SEVERITY["HIGH"])

        # 4. Email validation
        email = record.get("email", "").strip()
        if email and not EMAIL_PATTERN.match(email):
            add_issue("INVALID_EMAIL", "email", SEVERITY["LOW"])

        # 5. Phone validation
        phone = record.get("phone", "").strip()
        if phone and not PHONE_PATTERN.match(phone):
            add_issue("INVALID_PHONE", "phone", SEVERITY["LOW"])

        # 6. Watchlist name match
        full_name_lower = record.get("full_name", "").strip().lower()
        if full_name_lower in MOCK_WATCHLIST_NAMES:
            add_issue("WATCHLIST_NAME_MATCH", "full_name", SEVERITY["HIGH"])

        # 7. Watchlist ID match
        if id_number in MOCK_WATCHLIST_IDS:
            add_issue("WATCHLIST_ID_MATCH", "id_number", SEVERITY["HIGH"])

        # Aggregate severity and status
        if issues:
            severities = [i["severity"] for i in issues]
            if "HIGH" in severities:
                severity = "HIGH"
            elif "MEDIUM" in severities:
                severity = "MEDIUM"
            else:
                severity = "LOW"
            overall_status = "FLAGGED"
        else:
            severity       = ""
            overall_status = "PASSED"

        issue_types  = "; ".join(dict.fromkeys(i["issue_type"] for i in issues))
        remediation  = " | ".join(dict.fromkeys(i["note"]       for i in issues))

        return {
            **record,
            "row_num":          row_num,
            "overall_status":   overall_status,
            "severity":         severity,
            "issue_count":      len(issues),
            "issue_types":      issue_types,
            "remediation_notes": remediation,
            "_issues_detail":   issues,
        }

    # ------------------------------------------------------------------
    # Cross-record duplicate detection
    # ------------------------------------------------------------------

    def _detect_duplicates(self, records: List[Dict]) -> List[Dict]:
        id_seen:      Dict[str, int] = {}
        name_dob_seen: Dict[str, int] = {}

        for rec in records:
            id_num     = rec.get("id_number", "").strip().upper()
            name       = rec.get("full_name", "").strip().lower()
            dob        = rec.get("date_of_birth", "").strip()
            name_dob_k = f"{name}|{dob}"

            # Duplicate ID
            if id_num:
                if id_num in id_seen:
                    self._append_issue(rec, "DUPLICATE_ID", "HIGH")
                else:
                    id_seen[id_num] = rec["row_num"]

            # Duplicate client (same name + DOB)
            if name and dob:
                if name_dob_k in name_dob_seen:
                    self._append_issue(rec, "DUPLICATE_CLIENT", "MEDIUM")
                else:
                    name_dob_seen[name_dob_k] = rec["row_num"]

        return records

    @staticmethod
    def _append_issue(rec: Dict, issue_type: str, sev: str) -> None:
        note = REMEDIATION_NOTES[issue_type]
        existing_types = rec.get("issue_types", "")
        existing_notes = rec.get("remediation_notes", "")

        rec["issue_types"]       = (existing_types + f"; {issue_type}").lstrip("; ")
        rec["remediation_notes"] = (existing_notes + f" | {note}").lstrip(" | ")
        rec["overall_status"]    = "FLAGGED"
        rec["issue_count"]       = rec.get("issue_count", 0) + 1

        # Escalate severity if new issue is higher
        current_sev = rec.get("severity", "")
        order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "": 3}
        if order.get(sev, 3) < order.get(current_sev, 3):
            rec["severity"] = sev
