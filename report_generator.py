"""
report_generator.py
-------------------
Generates human-readable text summaries and machine-readable CSV reports
from FRT run results.
"""

import csv
import logging
from pathlib import Path
from datetime import datetime


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _count_statuses(results: list[dict]) -> dict[str, int]:
    counts = {"PASS": 0, "FAIL": 0, "ERROR": 0}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return counts


def _failure_rate(counts: dict[str, int], total: int) -> float:
    if total == 0:
        return 0.0
    return (counts["FAIL"] + counts["ERROR"]) / total * 100


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_report(results: list[dict],
                    firmware_data: dict,
                    output_dir: Path,
                    logger: logging.Logger) -> None:
    """
    Write both a plain-text summary and a CSV detail report, then
    print the summary to the logger.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    txt_path   = output_dir / f"frt_report_{timestamp}.txt"
    csv_path   = output_dir / f"frt_report_{timestamp}.csv"

    _write_text_report(results, firmware_data, txt_path, logger)
    _write_csv_report(results, csv_path, logger)


def _write_text_report(results: list[dict],
                       firmware_data: dict,
                       path: Path,
                       logger: logging.Logger) -> None:
    total   = len(results)
    counts  = _count_statuses(results)
    f_rate  = _failure_rate(counts, total)

    lines = [
        "=" * 60,
        "  FIRMWARE REGRESSION TEST – SUMMARY REPORT",
        "=" * 60,
        f"  Device ID        : {firmware_data.get('device_id', 'N/A')}",
        f"  Firmware Version : {firmware_data.get('firmware_version', 'N/A')}",
        f"  Run Timestamp    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "-" * 60,
        f"  Total Tests      : {total}",
        f"  Passed           : {counts['PASS']}",
        f"  Failed           : {counts['FAIL']}",
        f"  Errors           : {counts['ERROR']}",
        f"  Failure Rate     : {f_rate:.1f}%",
        "=" * 60,
    ]

    # Failures section
    failures = [r for r in results if r["status"] in ("FAIL", "ERROR")]
    if failures:
        lines.append("\n  FAILURES / ERRORS")
        lines.append("-" * 60)
        for r in failures:
            lines.append(
                f"  [{r['status']}]  {r['id']} – {r['name']}\n"
                f"          Register  : {r['register']} -> {r['canonical_name']}\n"
                f"          CMIS ver  : {r['cmis_version']}\n"
                f"          Address   : {r['address']}\n"
                f"          {r['message']}"
            )
    else:
        lines.append("\n  All tests passed. No failures to report.")

    lines.append("=" * 60)
    report_text = "\n".join(lines)

    path.write_text(report_text, encoding="utf-8")
    logger.info("\n%s", report_text)
    logger.info("Text report saved → %s", path)


def _write_csv_report(results: list[dict],
                      path: Path,
                      logger: logging.Logger) -> None:
    fieldnames = [
        "id", "name", "cmis_version", "register",
        "canonical_name", "address", "expected",
        "actual", "status", "message", "description",
    ]
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    logger.info("CSV  report saved → %s", path)
