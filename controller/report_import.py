"""
PeekShield - USB Discovery Report Importer

Imports JSON reports from Windows endpoints into the local inventory.
This module does not perform USB blocking or unblocking.
"""

import json
from pathlib import Path

from controller.device_inventory import update_agent_inventory


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"
MAX_REPORT_SIZE = 1024 * 1024  # 1 MB


def import_report(report_path):
    """Validate and import one JSON discovery report."""

    path = Path(report_path).resolve(strict=True)

    # Only allow reports stored inside the reports directory.
    if not path.is_relative_to(REPORTS_DIR.resolve()):
        raise ValueError("Report must be inside the reports folder.")

    if not path.is_file():
        raise ValueError("Report path must point to a file.")

    if path.stat().st_size > MAX_REPORT_SIZE:
        raise ValueError("Report is too large. Maximum size is 1 MB.")

    try:
        with path.open("r", encoding="utf-8") as file:
            report = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Report contains invalid JSON: {error}"
        ) from error

    except OSError as error:
        raise RuntimeError(
            f"Could not read report: {error}"
        ) from error

    # Validate and save using our existing inventory module.
    return update_agent_inventory(report)
