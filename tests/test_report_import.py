
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from controller.report_import import import_report


class TestReportImport(unittest.TestCase):

    def setUp(self):
        self.project_root = Path(__file__).resolve().parent.parent
        self.reports_dir = self.project_root / "reports"
        self.reports_dir.mkdir(exist_ok=True)

        self.valid_report = {
            "agent_id": "001",
            "agent_name": "Windows-PC",
            "status": "success",
            "devices": [
                {
                    "device_name": "SanDisk USB",
                    "device_instance_id": "USBSTOR\\DISK&SANDISK",
                    "device_type": "USB Storage",
                }
            ],
        }

        self.report_path = self.reports_dir / "test_report.json"

    def tearDown(self):
        if self.report_path.exists():
            self.report_path.unlink()

    def test_valid_report_import(self):
        self.report_path.write_text(
            json.dumps(self.valid_report),
            encoding="utf-8",
        )

        with patch(
            "controller.report_import.update_agent_inventory"
        ) as mock_update:

            mock_update.return_value = {
                "agent_id": "001",
                "agent_name": "Windows-PC",
                "device_count": 1,
            }

            result = import_report(self.report_path)

            self.assertEqual(result["agent_id"], "001")
            mock_update.assert_called_once()

    def test_invalid_json_rejected(self):
        self.report_path.write_text(
            "{invalid json}",
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            import_report(self.report_path)

    def test_invalid_device_data_rejected(self):
        invalid_report = {
            "agent_id": "001",
            "agent_name": "Windows-PC",
            "status": "success",
            "devices": [
                {
                    "device_name": "",
                    "device_instance_id": "USBSTOR\\DISK",
                }
            ],
        }

        self.report_path.write_text(
            json.dumps(invalid_report),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            import_report(self.report_path)

    def test_oversized_report_rejected(self):
        self.report_path.write_text(
            " " * (1024 * 1024 + 1),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            import_report(self.report_path)

    def test_file_outside_reports_folder_rejected(self):
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".json",
            encoding="utf-8",
            delete=False,
        ) as file:
            file.write(json.dumps(self.valid_report))
            outside_path = Path(file.name)

        try:
            with self.assertRaises(ValueError):
                import_report(outside_path)
        finally:
            outside_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
