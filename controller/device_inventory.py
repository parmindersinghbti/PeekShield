
"""
PeekShield - USB Device Inventory

Validates and stores USB discovery reports received from endpoints.
This module does not block, unblock, or modify devices.
"""

import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INVENTORY_FILE = PROJECT_ROOT / "config" / "device_inventory.json"

MAX_DEVICES_PER_REPORT = 1000


def validate_report(report):
    """Validate a complete USB discovery report."""

    if not isinstance(report, dict):
        raise ValueError("Discovery report must be an object.")

    agent_id = report.get("agent_id")
    agent_name = report.get("agent_name")
    status = report.get("status")
    devices = report.get("devices")

    if not isinstance(agent_id, str) or not agent_id.strip():
        raise ValueError("Invalid or missing agent_id.")

    if not isinstance(agent_name, str) or not agent_name.strip():
        raise ValueError("Invalid or missing agent_name.")

    if status != "success":
        raise ValueError("Discovery report was not successful.")

    if not isinstance(devices, list):
        raise ValueError("Devices must be a list.")

    if len(devices) > MAX_DEVICES_PER_REPORT:
        raise ValueError("Report contains too many devices.")

    validated_devices = []
    seen_ids = set()

    for index, device in enumerate(devices, start=1):

        if not isinstance(device, dict):
            raise ValueError(
                f"Device entry {index} must be an object."
            )

        name = device.get("device_name")
        instance_id = device.get("device_instance_id")

        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                f"Device entry {index} has an invalid device name."
            )

        if not isinstance(instance_id, str) or not instance_id.strip():
            raise ValueError(
                f"Device entry {index} has an invalid instance ID."
            )

        name = name.strip()
        instance_id = instance_id.strip()

        # Remove duplicate device IDs from the same report.
        if instance_id in seen_ids:
            continue

        seen_ids.add(instance_id)

        validated_devices.append({
            "device_name": name,
            "device_instance_id": instance_id,
            "device_type": "USB Storage",
        })

    return {
        "agent_id": agent_id.strip(),
        "agent_name": agent_name.strip(),
        "status": "success",
        "device_count": len(validated_devices),
        "devices": validated_devices,
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }


def load_inventory():
    """Load previously stored USB inventory."""

    if not INVENTORY_FILE.exists():
        return {"version": 1, "agents": []}

    try:
        with INVENTORY_FILE.open("r", encoding="utf-8") as file:
            inventory = json.load(file)

        if not isinstance(inventory, dict):
            raise ValueError("Invalid inventory format.")

        if not isinstance(inventory.get("agents"), list):
            raise ValueError("Invalid agents list.")

        return inventory

    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise RuntimeError(
            f"Could not read USB inventory: {error}"
        ) from error


def save_inventory(inventory):
    """Save inventory atomically."""

    if not isinstance(inventory, dict):
        raise ValueError("Inventory must be an object.")

    if not isinstance(inventory.get("agents"), list):
        raise ValueError("Invalid agents list.")

    INVENTORY_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=INVENTORY_FILE.parent,
            delete=False
        ) as file:

            json.dump(inventory, file, indent=4)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

            temporary_path = Path(file.name)

        if os.name != "nt":
            os.chmod(temporary_path, 0o600)

        temporary_path.replace(INVENTORY_FILE)

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def update_agent_inventory(report):
    """Validate and store the latest report for an agent."""

    validated = validate_report(report)
    inventory = load_inventory()

    inventory["version"] = 1

    inventory["agents"] = [
        agent for agent in inventory["agents"]
        if agent.get("agent_id") != validated["agent_id"]
    ]

    inventory["agents"].append(validated)

    save_inventory(inventory)

    return validated


def get_agent_inventory(agent_id):
    """Retrieve the latest inventory for one agent."""

    if not isinstance(agent_id, str) or not agent_id.strip():
        raise ValueError("Agent ID cannot be empty.")

    inventory = load_inventory()

    for agent in inventory["agents"]:
        if agent.get("agent_id") == agent_id.strip():
            return agent

    return None
