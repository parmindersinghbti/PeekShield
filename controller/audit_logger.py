
"""
PeekShield - Audit Logging System
Author / Publisher: Parmindersinghbti

Records USB management actions for SOC auditing.
"""

import json
from pathlib import Path
from datetime import datetime, timezone
from threading import Lock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "audit.log"

_log_lock = Lock()


def log_action(agent_name, action, devices, result, details=None):
    """Record an action and its result in JSON Lines format."""

    if action not in ("BLOCK", "UNBLOCK"):
        raise ValueError("Unsupported action.")

    if not isinstance(agent_name, str) or not agent_name.strip():
        raise ValueError("Agent name is required.")

    if result not in ("SUCCESS", "FAILED", "CANCELLED", "PENDING"):
        raise ValueError("Invalid action result.")

    if not isinstance(devices, list):
        raise ValueError("Devices must be a list.")

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool": "PeekShield",
        "author": "Parmindersinghbti",
        "agent_name": agent_name,
        "action": action,
        "devices": devices,
        "result": result,
        "details": details
    }

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    with _log_lock:
        with LOG_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry) + "\n")

    return entry


def read_logs():
    """Read all available audit records."""

    if not LOG_FILE.exists():
        return []

    records = []

    with _log_lock:
        with LOG_FILE.open("r", encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue

                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    return records
