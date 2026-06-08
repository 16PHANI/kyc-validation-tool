"""
KYC Validation Dashboard — Streamlit Web Interface
Author: Boyinapalli Phani Shankar
GitHub: https://github.com/16PHANI/kyc-validation-tool

Run:
    streamlit run streamlit_app.py
"""
import io
import sys
import tempfile
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from generate_mock_data import generate as generate_mock
from src.report import ExcelReportGenerator
from src.validator import KYCValidator

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="KYC Validation Dashboard",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🔍 KYC Client Data Validation & Exception Reporting")
st.caption(
    "**Author: Boyinapalli Phani Shankar** · "
    "[GitHub](https://github.com/16PHANI/kyc-validation-tool)"
)
st.divider()

# ─────────────────────────────────────────────
# Sidebar — input controls
# ─────────────────────────────────────────────
with st.sidebar:
    st.header("📂 Input Data")
    source = st.radio(
        "Select data source",
        ["Use built-in mock data (520 records)", "Upload your own CSV"],
        index=0,
    )
    uploaded_file = None
    if source == "Upload your own CSV":
        uploaded_file = st.file_uploader(
            "Upload client CSV",
            type=["csv"],
            help=(
                "Required columns: client_id, full_name, date_of_birth, "
                "nationality, id_type, id_number, address, email, phone"
            ),
        )
    st.divider()
    st.markdown(
        "**Severity Guide**\n\n"
        "🔴 **HIGH** — Escalate immediately  \n"
        "🟠 **MEDIUM** — Review within 24 hrs  \n"
        "🟡 **LOW** — Correct at next touchpoint  \n"
        "✅ **PASSED** — No issues found"
    )
    st.divider()
    st.markdown(
        "**Validation Rules**\n\n"
        "1. Required field completeness  \n"
        "2. ID format (Passport/Aadhaar/PAN/NID)  \n"
        "3. Watchlist name screening  \n"
        "4. Watchlist ID screening  \n"
        "5. Duplicate ID detection  \n"
        "6. Duplicate client detection  \n"
        "7. Date of birth format  \n"
        "8. Email format  \n"
        "9. Phone format"
    )

# ─────────────────────────────────────────────
# Load data
# ─────────────────────────────────────────────
df_input: Optional[pd.DataFrame] = None

if source == "Use built-in mock data (520 records)":
    df_input = generate_mock()
elif uploaded_file is not None:
    try:
        df_input = pd.read_csv(uploaded_file, dtype=str).fillna("")
    except Exception as e:
        st.error(f"Could not read file: {e}")

if df_input is None:
    st.info("👈 Select a data source in the sidebar to begin.")
    st.stop()

# ─────────────────────────────────────────────
# Run validation (cached per unique dataset)
# ─────────────────────────────────────────────
@st.cache_data(show_spinner="Running KYC compliance validation rules…")
def run_validation(csv_bytes: bytes) -> dict:
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="wb") as tmp:
        tmp.write(csv_bytes)
        tmp_path = Path(tmp.name)
    results = KYCValidator().validate_file(tmp_path)
    tmp_path.unlink(missing_ok=True)
    # Convert DataFrames to dicts for cache serialisation
    results["all_records"]     = results["all_records"].to_dict("records")
    results["flagged_records"] = results["flagged_records"].to_dict("records")
    results["passed_records"]  = results["passed_records"].to_dict("records")
    return results


csv_bytes = df_input.to_csv(index=False).encode()
_r = run_validation(csv_bytes)

# Restore DataFrames after cache retrieval
total   = _r["total"]
passed  = _r["passed"]
flagged = _r["flagged"]
sc      = _r["severity_counts"]
flagged_df = pd.DataFrame(_r["flagged_records"])
all_df     = pd.DataFrame(_r["all_records"])

# ─────────────────────────────────────────────
# KPI Cards
# ─────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Records",   total)
c2.metric("✅ Passed",        passed,             f"{passed / total * 100:.1f}%")
c3.metric("🔴 HIGH",          sc.get("HIGH",   0))
c4.metric("🟠 MEDIUM",        sc.get("MEDIUM", 0))
c5.metric("🟡 LOW",           sc.get("LOW",    0))

st.divider()

# ─────────────────────────────────────────────
# Charts row
# ─────────────────────────────────────────────
left, right = st.columns(2)

with left:
    bar_data = pd.DataFrame({
        "Severity": ["HIGH", "MEDIUM", "LOW"],
        "Count":    [sc.get("HIGH", 0), sc.get("MEDIUM", 0), sc.get("LOW", 0)],
    })
    fig_bar = px.bar(
        bar_data, x="Severity", y="Count",
        color="Severity",
        color_discrete_map={
            "HIGH":   "#E53935",
            "MEDIUM": "#FB8C00",
            "LOW":    "#FDD835",
        },
        title="Exception Severity Distribution",
        template="plotly_white",
    )
    fig_bar.update_layout(showlegend=False, height=320)
    st.plotly_chart(fig_bar, use_container_width=True)

with right:
    pie_data = pd.DataFrame({
        "Status": ["Passed", "Flagged"],
        "Count":  [passed,   flagged],
    })
    fig_pie = px.pie(
        pie_data, names="Status", values="Count",
        color="Status",
        color_discrete_map={"Passed": "#43A047", "Flagged": "#E53935"},
        title="Passed vs Flagged",
        template="plotly_white",
        hole=0.45,
    )
    fig_pie.update_layout(height=320)
    st.plotly_chart(fig_pie, use_container_width=True)

st.divider()

# ─────────────────────────────────────────────
# Exception table
# ─────────────────────────────────────────────
st.subheader("📋 Exception Report")

if flagged_df.empty:
    st.success("No exceptions found — all records passed validation.")
else:
    sev_filter = st.multiselect(
        "Filter by severity",
        ["HIGH", "MEDIUM", "LOW"],
        default=["HIGH", "MEDIUM", "LOW"],
    )
    display_cols = [
        "row_num", "client_id", "full_name", "date_of_birth",
        "nationality", "severity", "issue_types", "remediation_notes",
    ]
    display_cols = [c for c in display_cols if c in flagged_df.columns]
    filtered = flagged_df[flagged_df["severity"].isin(sev_filter)][display_cols]

    st.dataframe(filtered, use_container_width=True, height=380)
    st.caption(
        f"Showing {len(filtered)} of {len(flagged_df)} flagged records. "
        "Download the full Excel report below for complete details."
    )

st.divider()

# ─────────────────────────────────────────────
# Download Excel report
# ─────────────────────────────────────────────
st.subheader("📥 Download Full Excel Report")

# Rebuild results dict with DataFrames for the report generator
import copy
results_for_report = copy.copy(_r)
results_for_report["all_records"]     = all_df
results_for_report["flagged_records"] = flagged_df
results_for_report["passed_records"]  = pd.DataFrame(_r["passed_records"])

buf = io.BytesIO()
ExcelReportGenerator().generate(results_for_report, buf)

st.download_button(
    label="⬇️  Download kyc_exception_report.xlsx",
    data=buf.getvalue(),
    file_name="kyc_exception_report.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    type="primary",
)
st.caption(
    "4-sheet report: **Summary** (KPIs + chart) · "
    "**All Records** · **Exception Report** · **Remediation Guide**"
)
