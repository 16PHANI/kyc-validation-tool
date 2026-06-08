# KYC Client Data Validation & Exception Reporting Tool

[![CI](https://github.com/16PHANI/kyc-validation-tool/actions/workflows/ci.yml/badge.svg)](https://github.com/16PHANI/kyc-validation-tool/actions)
![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Tests](https://img.shields.io/badge/tests-18%20passing-brightgreen)
![Excel](https://img.shields.io/badge/output-Excel%20%2B%20Streamlit-green)

**Author:** Boyinapalli Phani Shankar  
**GitHub:** https://github.com/16PHANI/kyc-validation-tool

A production-style Python pipeline that validates client onboarding records against KYC/AML compliance rules and generates a colour-coded 4-sheet Excel exception report — with an optional Streamlit web dashboard for live, interactive review.

---

## What it does

| Rule | Severity |
|------|----------|
| Missing required field (name, DOB, ID, address, email, phone…) | 🔴 HIGH |
| Invalid ID format (Passport / National ID / Aadhaar / PAN) | 🔴 HIGH |
| Watchlist name match (OFAC/AML-style screening) | 🔴 HIGH |
| Watchlist ID match | 🔴 HIGH |
| Duplicate ID number across records | 🔴 HIGH |
| Duplicate client (same name + DOB) | 🟠 MEDIUM |
| Invalid date of birth format | 🟠 MEDIUM |
| Invalid email format | 🟡 LOW |
| Invalid phone number format | 🟡 LOW |

**Output — 4-sheet Excel report:**
1. **Summary** — KPIs + severity bar chart
2. **All Records** — every record colour-coded by status
3. **Exception Report** — flagged records sorted HIGH → MEDIUM → LOW with remediation actions
4. **Remediation Guide** — reference table for compliance officers

---

## Prerequisites

- Python 3.9 or higher
- pip

---

## A–Z Setup & Execution

### Step 1 — Clone the repository

```bash
git clone https://github.com/16PHANI/kyc-validation-tool.git
cd kyc-validation-tool
```

### Step 2 — (Optional) Create a virtual environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Generate mock client data

```bash
python generate_mock_data.py
```

Creates `data/mock_clients.csv` — 520 records with intentional errors injected to exercise all nine validation rules.

### Step 5A — Run the CLI validator

```bash
python main.py
```

Expected output:
```
============================================================
  KYC Client Data Validation Tool
  Author: Boyinapalli Phani Shankar
============================================================

[1/3] Loading records from: data/mock_clients.csv
[2/3] Validation complete:
      Total processed : 520
      Passed          : 501  (96.3%)
      Flagged         : 19   (3.7%)
        HIGH          : 13
        MEDIUM        : 3
        LOW           : 3
[3/3] Generating Excel report: outputs/kyc_exception_report.xlsx
[DONE] Report saved to: outputs/kyc_exception_report.xlsx
```

Custom input/output paths:

```bash
python main.py --input data/my_clients.csv
python main.py --input data/my_clients.csv --output reports/kyc_q1.xlsx
python main.py --help
```

### Step 5B — Launch the Streamlit Web Dashboard

```bash
streamlit run streamlit_app.py
```

Opens in your browser at `http://localhost:8501`

- Upload any CSV or use the built-in mock dataset
- Live KPI cards, severity charts (bar + donut)
- Filterable exceptions table by severity level
- One-click Excel report download

### Step 6 — Run the test suite

```bash
pytest tests/ -v
```

Expected: **18 tests passing** across 10 test classes covering all 9 validation rules, severity escalation, duplicate detection, and a full integration test against the 520-record mock dataset.

---

## Project structure

```
kyc-validation-tool/
├── .github/
│   └── workflows/
│       └── ci.yml               # GitHub Actions — runs tests on every push
├── data/
│   └── mock_clients.csv         # Created by generate_mock_data.py
├── outputs/
│   └── kyc_exception_report.xlsx  # Created by main.py
├── src/
│   ├── __init__.py
│   ├── rules.py                 # Validation rules, regex patterns, watchlist
│   ├── validator.py             # KYCValidator class (9 rules + duplicate detection)
│   └── report.py                # ExcelReportGenerator (4-sheet workbook)
├── tests/
│   ├── __init__.py
│   └── test_validator.py        # 18 pytest tests across 10 test classes
├── config.yaml                  # Configurable rules — no code change needed
├── generate_mock_data.py        # 520-record mock dataset with injected errors
├── main.py                      # CLI entry point (argparse)
├── streamlit_app.py             # Interactive web dashboard
└── requirements.txt
```

---

## Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit: KYC client data validation & exception reporting tool"
git branch -M main
git remote add origin https://github.com/16PHANI/kyc-validation-tool.git
git push -u origin main
```

After pushing, the **CI badge** at the top of this README will turn green once GitHub Actions runs the test suite automatically.

---

## Technologies

- **Python 3.9+**
- **pandas** — data loading, validation logic
- **openpyxl** — 4-sheet Excel report with conditional formatting and charts
- **Streamlit + Plotly** — interactive web dashboard
- **pytest** — 18-test automated test suite
- **GitHub Actions** — CI/CD pipeline runs tests on every push
- **PyYAML** — externalised configuration
