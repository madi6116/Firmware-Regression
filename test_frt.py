"""
test_frt.py
-----------
Unit tests for frt_framework.py using pytest.

Run:  pytest test_frt.py -v
"""

import logging
import pytest

from frt_framework import (
    normalise_register_name,
    get_actual_value,
    validate_test_case,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def logger():
    """Return a silent logger so test output stays clean."""
    log = logging.getLogger("frt_test")
    log.addHandler(logging.NullHandler())
    return log


@pytest.fixture
def sample_firmware():
    return {
        "device_id": "TEST-DEVICE-001",
        "firmware_version": "1.0.0",
        "register_dump": {
            "cmis_4.0": {
                "0x03": "0x01",
                "0x0E": "0x19",
            },
            "cmis_5.3": {
                "0x95": "0x00",
                "0x28": "0x44",
            },
        },
    }


# ---------------------------------------------------------------------------
# normalise_register_name
# ---------------------------------------------------------------------------

class TestNormaliseRegisterName:
    def test_known_cmis40_name(self):
        assert normalise_register_name("Temp_MSB", "4.0") == "TemperatureMSB"

    def test_known_cmis53_name(self):
        assert normalise_register_name("TxPwrHighAlarm", "5.3") == "TxPowerHighAlarm"

    def test_unknown_name_passthrough(self):
        """Unrecognised names should be returned unchanged."""
        assert normalise_register_name("UnknownReg", "4.0") == "UnknownReg"

    def test_unknown_version_passthrough(self):
        """Unsupported version should return name unchanged."""
        assert normalise_register_name("ModuleState", "3.0") == "ModuleState"


# ---------------------------------------------------------------------------
# get_actual_value
# ---------------------------------------------------------------------------

class TestGetActualValue:
    def test_present_cmis40(self, sample_firmware):
        assert get_actual_value(sample_firmware, "0x03", "4.0") == "0x01"

    def test_present_cmis53(self, sample_firmware):
        assert get_actual_value(sample_firmware, "0x28", "5.3") == "0x44"

    def test_missing_address(self, sample_firmware):
        assert get_actual_value(sample_firmware, "0xFF", "4.0") is None

    def test_missing_version(self, sample_firmware):
        assert get_actual_value(sample_firmware, "0x03", "9.9") is None


# ---------------------------------------------------------------------------
# validate_test_case
# ---------------------------------------------------------------------------

class TestValidateTestCase:
    def _make_tc(self, tc_id, register, address, expected, version="4.0"):
        return {
            "id": tc_id,
            "name": f"Test {tc_id}",
            "cmis_version": version,
            "register": register,
            "address": address,
            "expected_value": expected,
            "description": "",
        }

    def test_pass_result(self, sample_firmware, logger):
        tc     = self._make_tc("TC001", "ModuleState", "0x03", "0x01", "4.0")
        result = validate_test_case(tc, sample_firmware, logger)
        assert result["status"] == "PASS"
        assert result["actual"] == "0x01"

    def test_fail_result(self, sample_firmware, logger):
        tc     = self._make_tc("TC002", "Temp_MSB", "0x0E", "0xFF", "4.0")
        result = validate_test_case(tc, sample_firmware, logger)
        assert result["status"] == "FAIL"
        assert result["actual"] == "0x19"

    def test_error_missing_register(self, sample_firmware, logger):
        tc     = self._make_tc("TC003", "Ghost", "0xAA", "0x00", "4.0")
        result = validate_test_case(tc, sample_firmware, logger)
        assert result["status"] == "ERROR"
        assert result["actual"] == "N/A"

    def test_canonical_name_in_result(self, sample_firmware, logger):
        tc     = self._make_tc("TC004", "TxPwrHighAlarm", "0x95", "0x00", "5.3")
        result = validate_test_case(tc, sample_firmware, logger)
        assert result["canonical_name"] == "TxPowerHighAlarm"

    def test_result_contains_all_keys(self, sample_firmware, logger):
        tc     = self._make_tc("TC005", "DataPathState", "0x28", "0x44", "5.3")
        result = validate_test_case(tc, sample_firmware, logger)
        expected_keys = {
            "id", "name", "register", "canonical_name", "cmis_version",
            "address", "expected", "actual", "status", "message", "description",
        }
        assert expected_keys.issubset(result.keys())
