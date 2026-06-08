"""
KYC Client Data Validation & Exception Reporting Tool
Author: Boyinapalli Phani Shankar
GitHub: https://github.com/16PHANI/kyc-validation-tool

Usage:
    python main.py
    python main.py --input data/my_clients.csv
    python main.py --input data/my_clients.csv --output reports/kyc.xlsx
    python main.py --help
    streamlit run streamlit_app.py
"""
import argparse
import sys
from pathlib import Path

from src.validator import KYCValidator
from src.report import ExcelReportGenerator


def _build_parser():
    parser = argparse.ArgumentParser(
        prog="kyc-validation-tool",
        description="KYC Client Data Validation & Exception Reporting Tool\nAuthor: Boyinapalli Phani Shankar",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py\n"
            "  python main.py --input data/clients.csv\n"
            "  python main.py --input data/clients.csv --output reports/kyc.xlsx\n"
            "  streamlit run streamlit_app.py     (web dashboard)\n\n"
            "Required CSV columns:\n"
            "  client_id, full_name, date_of_birth, nationality,\n"
            "  id_type, id_number, address, email, phone\n\n"
            "id_type must be one of: PASSPORT | NATIONAL_ID | AADHAAR | PAN"
        ),
    )
    parser.add_argument(
        "--input", "-i",
        default="data/mock_clients.csv",
        metavar="FILE",
        help="Input client CSV  (default: data/mock_clients.csv)",
    )
    parser.add_argument(
        "--output", "-o",
        default="outputs/kyc_exception_report.xlsx",
        metavar="FILE",
        help="Output Excel report  (default: outputs/kyc_exception_report.xlsx)",
    )
    return parser


def main(argv=None):
    args        = _build_parser().parse_args(argv)
    input_path  = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        print("[ERROR] Input file not found: {}".format(input_path))
        print("        Run 'python generate_mock_data.py' first.")
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("  KYC Client Data Validation Tool")
    print("  Author: Boyinapalli Phani Shankar")
    print("=" * 60)
    print("\n[1/3] Loading records from: {}".format(input_path))

    results = KYCValidator().validate_file(input_path)

    total   = results["total"]
    passed  = results["passed"]
    flagged = results["flagged"]
    sc      = results["severity_counts"]

    print("\n[2/3] Validation complete:")
    print("      Total processed : {}".format(total))
    print("      Passed          : {}  ({:.1f}%)".format(passed,  passed  / total * 100))
    print("      Flagged         : {}  ({:.1f}%)".format(flagged, flagged / total * 100))
    print("        HIGH          : {}".format(sc.get("HIGH",   0)))
    print("        MEDIUM        : {}".format(sc.get("MEDIUM", 0)))
    print("        LOW           : {}".format(sc.get("LOW",    0)))

    print("\n[3/3] Generating Excel report: {}".format(output_path))
    ExcelReportGenerator().generate(results, output_path)

    print("\n[DONE] Report saved to: {}".format(output_path))
    print("       Open the file to review exceptions and remediation actions.")
    print("\n  TIP: Run 'streamlit run streamlit_app.py' for the web dashboard.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
