# Firmware Regression Testing (FRT) Framework

A Python automation framework that validates simulated firmware register outputs against structured test cases, modelled after real-world CMIS (Common Management Interface Specification) module testing workflows.

---

## Project Structure

```
firmware_regression/
├── frt_framework.py      # Core validation engine + CLI entry point
├── report_generator.py   # Text summary + CSV report generation
├── test_frt.py           # pytest unit tests
├── test_cases.json       # Test case definitions (register, address, expected value)
├── firmware_output.json  # Simulated firmware register dump
└── output/               # Generated logs + reports (auto-created on first run)
```

---

## Features

- **Register validation** – compares actual hex register values against expected values
- **Version-aware naming** – normalises register names across CMIS 4.0 → 5.3
- **Pass / Fail / Error classification** – clear per-test status with delta reporting on failures
- **Structured logging** – timestamped log file plus console output via Python `logging`
- **Dual report output** – human-readable `.txt` summary and machine-readable `.csv` detail
- **CLI support** – override input/output paths via `argparse` flags
- **Unit tests** – full pytest suite covering validation logic

---

## Quick Start

### 1. Install dependencies

```bash
pip install pytest
```

No third-party libraries are required to run the framework itself.

### 2. Run the framework

```bash
python frt_framework.py
```

Or with explicit paths:

```bash
python frt_framework.py --tests test_cases.json --firmware firmware_output.json --output output/
```

### 3. Check output

```
output/
├── frt_run_<timestamp>.log        # Full debug log
├── frt_report_<timestamp>.txt     # Human-readable summary
└── frt_report_<timestamp>.csv     # Detailed results table
```

### 4. Run unit tests

```bash
pytest test_frt.py -v
```

---

## Sample Report Output

```
============================================================
  FIRMWARE REGRESSION TEST – SUMMARY REPORT
============================================================
  Device ID        : QSFP-DD-400G-001
  Firmware Version : 2.4.1
  Run Timestamp    : 2026-03-04 09:00:00
------------------------------------------------------------
  Total Tests      : 8
  Passed           : 6
  Failed           : 1
  Errors           : 1
  Failure Rate     : 25.0%
============================================================

  FAILURES / ERRORS
------------------------------------------------------------
  [FAIL]  TC002 – Temperature MSB
          Register  : Temp_MSB → TemperatureMSB
          CMIS ver  : 4.0
          Address   : 0x0E
          actual=0x1C does not match expected=0x19  (Δ = +3)

  [ERROR] TC001 – ...
          Register not found in firmware dump
============================================================
```

---

## Test Case Format (`test_cases.json`)

```json
{
  "id": "TC001",
  "name": "Module State Register",
  "cmis_version": "4.0",
  "register": "ModuleState",
  "address": "0x03",
  "expected_value": "0x01",
  "description": "Verify module is in Ready state"
}
```

| Field            | Description                                      |
|------------------|--------------------------------------------------|
| `id`             | Unique test identifier (e.g. `TC001`)            |
| `name`           | Human-readable test name                         |
| `cmis_version`   | CMIS spec version (`"4.0"` or `"5.3"`)           |
| `register`       | Register name (will be normalised automatically) |
| `address`        | Hex register address (e.g. `"0x03"`)             |
| `expected_value` | Expected hex value (e.g. `"0x01"`)               |
| `description`    | Optional description of what is being verified   |

---

## Firmware Dump Format (`firmware_output.json`)

```json
{
  "device_id": "QSFP-DD-400G-001",
  "firmware_version": "2.4.1",
  "register_dump": {
    "cmis_4.0": { "0x03": "0x01", "0x0E": "0x19" },
    "cmis_5.3": { "0x95": "0x00", "0x28": "0x44" }
  }
}
```

---

## Extending the Framework

**Add a new CMIS version** – update `CMIS_NAME_MAP` in `frt_framework.py`:
```python
CMIS_NAME_MAP["6.0"] = {
    "NewRegName": "CanonicalName",
}
```

**Add new test cases** – append entries to `test_cases.json` following the schema above.

**Add new register data** – add a `"cmis_6.0"` block to `firmware_output.json`.

---

## CLI Reference

```
python frt_framework.py [OPTIONS]

Options:
  --tests     Path to test cases JSON    (default: test_cases.json)
  --firmware  Path to firmware dump JSON (default: firmware_output.json)
  --output    Output directory           (default: output/)
```

---

## Running in VS Code

See **VS Code Setup** section below for workspace configuration, launch profiles, and test discovery.
