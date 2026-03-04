"""
frt_framework.py
----------------
Firmware Regression Testing (FRT) Framework
Validates simulated firmware register outputs against expected test case values.

Usage:
    python frt_framework.py
    python frt_framework.py --tests test_cases.json --firmware firmware_output.json
    python frt_framework.py --tests test_cases.json --firmware firmware_output.json --output results/
"""

import json
import logging
import argparse
from pathlib import Path
from datetime import datetime

from report_generator import generate_report


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

def setup_logger(output_dir: Path) -> logging.Logger:
    """Configure console + file logger."""
    output_dir.mkdir(parents=True, exist_ok=True)
    log_path = output_dir / f"frt_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    logger = logging.getLogger("frt")
    logger.setLevel(logging.DEBUG)

    fmt = logging.Formatter("%(asctime)s  %(levelname)-8s  %(message)s",
                            datefmt="%Y-%m-%d %H:%M:%S")

    # File handler (DEBUG and above)
    fh = logging.FileHandler(log_path)
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    # Console handler (INFO and above)
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)

    logger.addHandler(fh)
    logger.addHandler(ch)
    return logger


# ---------------------------------------------------------------------------
# CMIS register-name normalisation
# ---------------------------------------------------------------------------

# Mapping of legacy CMIS 4.0 register names → canonical CMIS 5.3 names.
# Extend this dict as new standardisation requirements are identified.
CMIS_NAME_MAP: dict[str, dict[str, str]] = {
    "4.0": {
        "ModuleState":  "ModuleState",
        "Temp_MSB":     "TemperatureMSB",
        "Temp_LSB":     "TemperatureLSB",
        "VendorName":   "VendorName",
    },
    "5.3": {
        "TxPwrHighAlarm": "TxPowerHighAlarm",
        "RxPwrLowWarn":   "RxPowerLowWarning",
        "DataPathState":  "DataPathState",
        "MediaType":      "MediaType",
    },
}


def normalise_register_name(name: str, version: str) -> str:
    """Return the canonical register name for the given CMIS version."""
    return CMIS_NAME_MAP.get(version, {}).get(name, name)


# ---------------------------------------------------------------------------
# Core validation logic
# ---------------------------------------------------------------------------

def load_json(path: Path) -> dict:
    """Load and return a JSON file; raise FileNotFoundError with a clear message."""
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    with path.open() as f:
        return json.load(f)


def get_actual_value(firmware_data: dict, address: str, version: str) -> str | None:
    """
    Look up a register value in the firmware dump.

    The dump is keyed by 'cmis_<version>' then by hex address string.
    Returns None if the address is not present.
    """
    version_key = f"cmis_{version}"
    dump = firmware_data.get("register_dump", {})
    return dump.get(version_key, {}).get(address)


def validate_test_case(tc: dict, firmware_data: dict, logger: logging.Logger) -> dict:
    """
    Run a single test case and return a result dict.

    Result keys: id, name, register, canonical_name, version,
                 address, expected, actual, status, message
    """
    tc_id       = tc["id"]
    name        = tc["name"]
    version     = tc["cmis_version"]
    register    = tc["register"]
    address     = tc["address"]
    expected    = tc["expected_value"]

    canonical   = normalise_register_name(register, version)
    actual      = get_actual_value(firmware_data, address, version)

    logger.debug("Testing %s | reg=%s (->%s) | addr=%s | expected=%s",
                 tc_id, register, canonical, address, expected)

    if actual is None:
        status  = "ERROR"
        message = f"Register {address} not found in firmware dump (CMIS {version})"
        logger.warning("[%s] %s - %s", tc_id, status, message)
    elif actual == expected:
        status  = "PASS"
        message = f"actual={actual} matches expected={expected}"
        logger.info("[%s] %s - %s: %s", tc_id, status, name, message)
    else:
        status  = "FAIL"
        message = (f"actual={actual} does not match expected={expected}  "
                   f"(delta = {int(actual, 16) - int(expected, 16):+d})")
        logger.warning("[%s] %s - %s: %s", tc_id, status, name, message)

    return {
        "id":             tc_id,
        "name":           name,
        "register":       register,
        "canonical_name": canonical,
        "cmis_version":   version,
        "address":        address,
        "expected":       expected,
        "actual":         actual if actual is not None else "N/A",
        "status":         status,
        "message":        message,
        "description":    tc.get("description", ""),
    }


def run_test_suite(test_cases: list[dict],
                   firmware_data: dict,
                   logger: logging.Logger) -> list[dict]:
    """Execute all test cases and return the list of result dicts."""
    results = []
    logger.info("=" * 60)
    logger.info("Starting FRT run  |  %d test cases", len(test_cases))
    logger.info("Device : %s", firmware_data.get("device_id", "unknown"))
    logger.info("FW ver : %s", firmware_data.get("firmware_version", "unknown"))
    logger.info("=" * 60)

    for tc in test_cases:
        results.append(validate_test_case(tc, firmware_data, logger))

    return results


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Firmware Regression Testing (FRT) Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--tests",    default="test_cases.json",
                        help="Path to test cases JSON  (default: test_cases.json)")
    parser.add_argument("--firmware", default="firmware_output.json",
                        help="Path to firmware dump JSON (default: firmware_output.json)")
    parser.add_argument("--output",   default="output/",
                        help="Directory for logs & reports (default: output/)")
    return parser.parse_args()


def main() -> None:
    args        = parse_args()
    output_dir  = Path(args.output)
    logger      = setup_logger(output_dir)

    # Load inputs
    test_data     = load_json(Path(args.tests))
    firmware_data = load_json(Path(args.firmware))

    test_cases = test_data.get("test_cases", [])
    if not test_cases:
        logger.error("No test cases found in %s", args.tests)
        return

    # Run suite
    results = run_test_suite(test_cases, firmware_data, logger)

    # Generate report
    generate_report(results, firmware_data, output_dir, logger)


if __name__ == "__main__":
    main()
