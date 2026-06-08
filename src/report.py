"""
KYC Excel Exception Report Generator
Author: Boyinapalli Phani Shankar

Produces a 4-sheet Excel report:
  Sheet 1 — Summary      : KPIs, severity breakdown, bar chart
  Sheet 2 — All Records  : Every record with status colour-coding
  Sheet 3 — Exceptions   : Flagged records sorted HIGH → MEDIUM → LOW
  Sheet 4 — Remediation  : Reference guide for remediation actions
"""
from pathlib import Path
from typing import Dict, Any

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.chart import BarChart, Reference


# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
_C = {
    "HDR_BG":   "1F4E79",   # dark blue  — header backgrounds
    "HDR_FG":   "FFFFFF",   # white      — header text
    "HIGH_BG":  "FFB3B3",   # red tint   — HIGH severity
    "MED_BG":   "FFE0B2",   # amber tint — MEDIUM severity
    "LOW_BG":   "FFF9C4",   # yellow     — LOW severity
    "PASS_BG":  "C8E6C9",   # green      — PASSED
    "ALT_ROW":  "F5F5F5",   # light grey — alternating rows
    "RED_HDR":  "C0392B",   # red        — exception sheet header
    "TITLE_FG": "1F4E79",   # dark blue  — titles
}

_SEV_BG = {
    "HIGH":   _C["HIGH_BG"],
    "MEDIUM": _C["MED_BG"],
    "LOW":    _C["LOW_BG"],
    "":       _C["PASS_BG"],
}

_SEV_ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}

_THIN = Side(style="thin", color="AAAAAA")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _hdr(cell, fg: str = "FFFFFF", bg: str = "1F4E79",
         bold: bool = True, center: bool = True, size: int = 11) -> None:
    cell.font  = Font(bold=bold, color=fg, name="Calibri", size=size)
    cell.fill  = PatternFill("solid", fgColor=bg)
    if center:
        cell.alignment = Alignment(horizontal="center", vertical="center",
                                   wrap_text=True)


def _border(cell) -> None:
    cell.border = _BORDER


def _col_letter(ws, col: int) -> str:
    from openpyxl.utils import get_column_letter
    return get_column_letter(col)


# ---------------------------------------------------------------------------
# Report generator
# ---------------------------------------------------------------------------

class ExcelReportGenerator:

    def generate(self, results: Dict[str, Any], output_path: Path) -> None:
        wb = Workbook()
        self._summary(wb, results)
        self._all_records(wb, results)
        self._exceptions(wb, results)
        self._remediation_guide(wb)
        wb.save(output_path)

    # ------------------------------------------------------------------
    # Sheet 1 — Summary
    # ------------------------------------------------------------------

    def _summary(self, wb: Workbook, results: Dict) -> None:
        ws = wb.active
        ws.title = "Summary"
        ws.column_dimensions["A"].width = 34
        ws.column_dimensions["B"].width = 18
        ws.column_dimensions["C"].width = 18

        # Title
        t = ws.cell(row=1, column=1,
                    value="KYC Client Data Validation — Exception Report")
        t.font = Font(bold=True, size=16, name="Calibri", color=_C["TITLE_FG"])
        ws.merge_cells("A1:C1")
        t.alignment = Alignment(horizontal="center")

        sub = ws.cell(row=2, column=1,
                      value="github.com/16PHANI/kyc-validation-tool  |  Author: Boyinapalli Phani Shankar")
        sub.font = Font(size=9, italic=True, name="Calibri", color="555555")
        ws.merge_cells("A2:C2")
        sub.alignment = Alignment(horizontal="center")

        # Section header — Validation Results
        sh = ws.cell(row=4, column=1, value="Validation Results")
        _hdr(sh)
        ws.merge_cells("A4:B4")

        def kv(row, label, val, bg=None):
            c1 = ws.cell(row=row, column=1, value=label)
            c2 = ws.cell(row=row, column=2, value=val)
            c1.font = Font(bold=True, name="Calibri", size=10)
            c2.font = Font(name="Calibri", size=10)
            for c in (c1, c2):
                if bg:
                    c.fill = PatternFill("solid", fgColor=bg)
                c.alignment = Alignment(vertical="center")
                _border(c)

        total   = results["total"]
        passed  = results["passed"]
        flagged = results["flagged"]
        sc      = results["severity_counts"]

        kv(5,  "Total Records Processed",  total)
        kv(6,  "Records Passed",            passed,  bg=_C["PASS_BG"])
        kv(7,  "Records Flagged",           flagged, bg=_C["HIGH_BG"])
        kv(8,  "Pass Rate (%)",
           f"{passed / total * 100:.1f}%" if total else "0%")

        sh2 = ws.cell(row=10, column=1, value="Severity Breakdown")
        _hdr(sh2)
        ws.merge_cells("A10:B10")

        kv(11, "HIGH Severity Flags",   sc.get("HIGH",   0), bg=_C["HIGH_BG"])
        kv(12, "MEDIUM Severity Flags", sc.get("MEDIUM", 0), bg=_C["MED_BG"])
        kv(13, "LOW Severity Flags",    sc.get("LOW",    0), bg=_C["LOW_BG"])

        # Chart data (column C)
        ws.cell(row=10, column=3, value="Count")
        ws.cell(row=11, column=3, value=sc.get("HIGH",   0))
        ws.cell(row=12, column=3, value=sc.get("MEDIUM", 0))
        ws.cell(row=13, column=3, value=sc.get("LOW",    0))

        chart = BarChart()
        chart.type          = "col"
        chart.title         = "Severity Distribution"
        chart.y_axis.title  = "Record Count"
        chart.width         = 14
        chart.height        = 9
        chart.grouping      = "clustered"

        data = Reference(ws, min_col=3, min_row=10, max_row=13)
        cats = Reference(ws, min_col=1, min_row=11, max_row=13)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        ws.add_chart(chart, "A16")

    # ------------------------------------------------------------------
    # Sheet 2 — All Records
    # ------------------------------------------------------------------

    def _all_records(self, wb: Workbook, results: Dict) -> None:
        ws  = wb.create_sheet(title="All Records")
        df  = results["all_records"].drop(columns=["_issues_detail"],
                                          errors="ignore")

        cols = [
            "row_num", "client_id", "full_name", "date_of_birth",
            "nationality", "id_type", "id_number", "email",
            "overall_status", "severity", "issue_count", "issue_types",
        ]
        cols = [c for c in cols if c in df.columns]

        labels = {
            "row_num":        "#",
            "client_id":      "Client ID",
            "full_name":      "Full Name",
            "date_of_birth":  "Date of Birth",
            "nationality":    "Nationality",
            "id_type":        "ID Type",
            "id_number":      "ID Number",
            "email":          "Email",
            "overall_status": "Status",
            "severity":       "Severity",
            "issue_count":    "Issues",
            "issue_types":    "Issue Type(s)",
        }
        widths = [5, 13, 24, 14, 13, 12, 18, 28, 10, 10, 7, 42]

        for i, col in enumerate(cols, 1):
            cell = ws.cell(row=1, column=i, value=labels.get(col, col))
            _hdr(cell)
            ws.column_dimensions[_col_letter(ws, i)].width = (
                widths[i - 1] if i <= len(widths) else 16
            )

        df_d = df[cols]
        for r_idx, row in df_d.iterrows():
            wr   = r_idx + 2
            stat = row.get("overall_status", "")
            sev  = row.get("severity", "")
            bg   = (_SEV_BG.get(sev, _C["PASS_BG"])
                    if stat == "FLAGGED"
                    else (_C["PASS_BG"] if wr % 2 != 0 else _C["ALT_ROW"]))
            for c_idx, val in enumerate(row, 1):
                cell = ws.cell(row=wr, column=c_idx, value=val)
                cell.fill      = PatternFill("solid", fgColor=bg)
                cell.alignment = Alignment(wrap_text=True, vertical="center")
                cell.font      = Font(name="Calibri", size=9)
                _border(cell)

        ws.freeze_panes   = "A2"
        ws.auto_filter.ref = ws.dimensions

    # ------------------------------------------------------------------
    # Sheet 3 — Exception Report
    # ------------------------------------------------------------------

    def _exceptions(self, wb: Workbook, results: Dict) -> None:
        ws = wb.create_sheet(title="Exception Report")
        df = results["flagged_records"].drop(columns=["_issues_detail"],
                                             errors="ignore")

        cols = [
            "row_num", "client_id", "full_name", "date_of_birth",
            "nationality", "id_type", "id_number",
            "severity", "issue_types", "remediation_notes",
        ]
        cols = [c for c in cols if c in df.columns]

        labels = {
            "row_num":            "#",
            "client_id":          "Client ID",
            "full_name":          "Full Name",
            "date_of_birth":      "Date of Birth",
            "nationality":        "Nationality",
            "id_type":            "ID Type",
            "id_number":          "ID Number",
            "severity":           "Severity",
            "issue_types":        "Issue Type(s)",
            "remediation_notes":  "Remediation Action Required",
        }
        widths = [5, 13, 24, 14, 13, 12, 18, 10, 36, 62]

        end_col = chr(64 + len(cols))

        # Title row
        title = ws.cell(row=1, column=1,
                        value="EXCEPTION REPORT — Client Records Requiring Compliance Review")
        title.font = Font(bold=True, size=13, color=_C["RED_HDR"], name="Calibri")
        ws.merge_cells(f"A1:{end_col}1")
        title.alignment = Alignment(horizontal="center")

        # Column headers
        for i, col in enumerate(cols, 1):
            cell = ws.cell(row=2, column=i, value=labels.get(col, col))
            _hdr(cell, bg=_C["RED_HDR"])
            ws.column_dimensions[_col_letter(ws, i)].width = (
                widths[i - 1] if i <= len(widths) else 16
            )

        if not df.empty:
            df_sorted = df.sort_values(
                "severity",
                key=lambda x: x.map(_SEV_ORDER).fillna(9),
            )
            for r_idx, (_, row) in enumerate(df_sorted[cols].iterrows()):
                wr  = r_idx + 3
                sev = row.get("severity", "LOW")
                bg  = _SEV_BG.get(sev, "FFFFFF")
                for c_idx, val in enumerate(row, 1):
                    cell               = ws.cell(row=wr, column=c_idx, value=val)
                    cell.fill          = PatternFill("solid", fgColor=bg)
                    cell.alignment     = Alignment(wrap_text=True, vertical="center")
                    cell.font          = Font(name="Calibri", size=9)
                    _border(cell)
                ws.row_dimensions[wr].height = 32

        ws.freeze_panes   = "A3"
        ws.auto_filter.ref = f"A2:{end_col}2"

    # ------------------------------------------------------------------
    # Sheet 4 — Remediation Guide
    # ------------------------------------------------------------------

    def _remediation_guide(self, wb: Workbook) -> None:
        ws = wb.create_sheet(title="Remediation Guide")
        ws.column_dimensions["A"].width = 28
        ws.column_dimensions["B"].width = 12
        ws.column_dimensions["C"].width = 58

        title = ws.cell(row=1, column=1, value="KYC Exception Remediation Reference Guide")
        title.font = Font(bold=True, size=13, color=_C["TITLE_FG"], name="Calibri")
        ws.merge_cells("A1:C1")
        title.alignment = Alignment(horizontal="center")

        for i, h in enumerate(["Issue Type", "Severity", "Remediation Action"], 1):
            _hdr(ws.cell(row=2, column=i))

        from .rules import REMEDIATION_NOTES

        severity_map = {
            "MISSING_REQUIRED_FIELD": "HIGH",
            "INVALID_ID_FORMAT":      "HIGH",
            "WATCHLIST_NAME_MATCH":   "HIGH",
            "WATCHLIST_ID_MATCH":     "HIGH",
            "DUPLICATE_ID":           "HIGH",
            "DUPLICATE_CLIENT":       "MEDIUM",
            "INVALID_DOB":            "MEDIUM",
            "INVALID_EMAIL":          "LOW",
            "INVALID_PHONE":          "LOW",
        }

        for r, (issue, note) in enumerate(REMEDIATION_NOTES.items(), 3):
            sev = severity_map.get(issue, "LOW")
            bg  = _SEV_BG.get(sev, "FFFFFF")
            for c_idx, val in enumerate([issue, sev, note], 1):
                cell           = ws.cell(row=r, column=c_idx, value=val)
                cell.fill      = PatternFill("solid", fgColor=bg)
                cell.alignment = Alignment(wrap_text=True, vertical="center")
                cell.font      = Font(name="Calibri", size=9,
                                      bold=(c_idx == 2))
                _border(cell)
            ws.row_dimensions[r].height = 36

