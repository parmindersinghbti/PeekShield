
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from controller.audit_logger import log_action, read_logs


class TestAuditLogger(unittest.TestCase):

    def test_log_action(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            with patch("controller.audit_logger.LOG_DIR", temp_path), \
                 patch("controller.audit_logger.LOG_FILE",
                       temp_path / "audit.log"):

                log_action(
                    "test-agent",
                    "BLOCK",
                    [{"device_name": "Kingston USB"}],
                    "SUCCESS"
                )

                records = read_logs()

                self.assertEqual(len(records), 1)
                self.assertEqual(records[0]["action"], "BLOCK")
                self.assertEqual(records[0]["result"], "SUCCESS")

    def test_invalid_action(self):
        with self.assertRaises(ValueError):
            log_action("test-agent", "DELETE", [], "SUCCESS")


if __name__ == "__main__":
    unittest.main()
