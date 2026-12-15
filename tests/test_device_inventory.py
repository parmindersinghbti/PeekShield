
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from controller import device_inventory


class TestDeviceInventory(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.inventory_file = Path(self.temp_dir.name) / "inventory.json"

        self.file_patcher = patch.object(
            device_inventory,
            "INVENTORY_FILE",
            self.inventory_file
        )
        self.file_patcher.start()

        self.report = {
            "agent_id": "001",
            "agent_name": "Windows-PC",
            "status": "success",
            "devices": [
                {
                    "device_name": "SanDisk Cruzer Blade",
                    "device_instance_id": "USBSTOR\\DISK\\SANDISK001"
                }
            ]
        }

    def tearDown(self):
        self.file_patcher.stop()
        self.temp_dir.cleanup()

    def test_valid_report(self):
        result = device_inventory.validate_report(self.report)

        self.assertEqual(result["agent_id"], "001")
        self.assertEqual(result["device_count"], 1)

    def test_empty_inventory(self):
        report = {
            "agent_id": "001",
            "agent_name": "Windows-PC",
            "status": "success",
            "devices": []
        }

        result = device_inventory.validate_report(report)

        self.assertEqual(result["device_count"], 0)
        self.assertEqual(result["devices"], [])

    def test_invalid_report(self):
        with self.assertRaises(ValueError):
            device_inventory.validate_report([])

    def test_failed_discovery_report(self):
        report = dict(self.report)
        report["status"] = "error"

        with self.assertRaises(ValueError):
            device_inventory.validate_report(report)

    def test_duplicate_devices_removed(self):
        report = dict(self.report)
        report["devices"] = [
            self.report["devices"][0],
            self.report["devices"][0]
        ]

        result = device_inventory.validate_report(report)

        self.assertEqual(result["device_count"], 1)

    def test_update_and_retrieve_inventory(self):
        device_inventory.update_agent_inventory(self.report)

        result = device_inventory.get_agent_inventory("001")

        self.assertIsNotNone(result)
        self.assertEqual(result["agent_name"], "Windows-PC")

    def test_multiple_agents(self):
        device_inventory.update_agent_inventory(self.report)

        second_report = {
            "agent_id": "002",
            "agent_name": "Windows-Laptop",
            "status": "success",
            "devices": []
        }

        device_inventory.update_agent_inventory(second_report)

        inventory = device_inventory.load_inventory()

        self.assertEqual(len(inventory["agents"]), 2)

    def test_updated_report_replaces_old_inventory(self):
        device_inventory.update_agent_inventory(self.report)

        updated_report = {
            "agent_id": "001",
            "agent_name": "Windows-PC",
            "status": "success",
            "devices": []
        }

        device_inventory.update_agent_inventory(updated_report)

        result = device_inventory.get_agent_inventory("001")

        self.assertEqual(result["device_count"], 0)

    def test_missing_agent(self):
        result = device_inventory.get_agent_inventory("999")

        self.assertIsNone(result)

    def test_inventory_persists_as_json(self):
        device_inventory.update_agent_inventory(self.report)

        with self.inventory_file.open(
            "r", encoding="utf-8"
        ) as file:
            saved = json.load(file)

        self.assertEqual(saved["agents"][0]["agent_id"], "001")


if __name__ == "__main__":
    unittest.main()
