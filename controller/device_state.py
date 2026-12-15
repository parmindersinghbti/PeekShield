
import json
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STATE_FILE = PROJECT_ROOT / "config" / "managed_devices.json"


def load_state():
    """Load PeekShield's managed-device records."""
    if not STATE_FILE.exists():
        return {
            "version": 1,
            "managed_devices": []
        }

    try:
        with STATE_FILE.open("r", encoding="utf-8") as file:
            state = json.load(file)

        if not isinstance(state, dict):
            raise ValueError("Invalid state file format.")

        if not isinstance(state.get("managed_devices"), list):
            raise ValueError("Invalid managed_devices data.")

        return state

    except (json.JSONDecodeError, OSError, ValueError) as error:
        raise RuntimeError(
            f"Could not safely read device state: {error}"
        ) from error


def save_state(state):
    """Save managed-device records safely."""
    if not isinstance(state, dict):
        raise ValueError("State must be a dictionary.")

    if not isinstance(state.get("managed_devices"), list):
        raise ValueError("managed_devices must be a list.")

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = STATE_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(state, file, indent=4)
        file.write("\n")

    temporary_file.replace(STATE_FILE)


def record_blocked_device(agent_name, device_instance_id, device_name):
    """Record a device after a successful block operation."""
    if not all(isinstance(value, str) and value.strip()
               for value in (agent_name, device_instance_id, device_name)):
        raise ValueError("Device information cannot be empty.")

    state = load_state()

    existing = any(
        device.get("agent_name") == agent_name
        and device.get("device_instance_id") == device_instance_id
        for device in state["managed_devices"]
    )

    if existing:
        return False

    state["managed_devices"].append({
        "agent_name": agent_name,
        "device_instance_id": device_instance_id,
        "device_name": device_name,
        "blocked_at": datetime.now(timezone.utc).isoformat()
    })

    save_state(state)
    return True


def get_managed_devices(agent_name):
    """Return devices recorded for a particular agent."""
    if not isinstance(agent_name, str) or not agent_name.strip():
        raise ValueError("Agent name cannot be empty.")

    state = load_state()

    return [
        device for device in state["managed_devices"]
        if device.get("agent_name") == agent_name
    ]


def remove_managed_device(agent_name, device_instance_id):
    """Remove a record after a successful restoration."""
    state = load_state()

    original_count = len(state["managed_devices"])

    state["managed_devices"] = [
        device for device in state["managed_devices"]
        if not (
            device.get("agent_name") == agent_name
            and device.get("device_instance_id") == device_instance_id
        )
    ]

    if len(state["managed_devices"]) == original_count:
        return False

    save_state(state)
    return True
