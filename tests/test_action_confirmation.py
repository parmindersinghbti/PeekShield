
import unittest
from unittest.mock import patch

from controller.action_confirmation import confirm_device_action


class TestActionConfirmation(unittest.TestCase):

    def setUp(self):
        self.devices = [
            {
                "device_name": "Kingston USB Drive",
                "device_instance_id": r"USBSTOR\DISK&VEN_KINGSTON"
            }
        ]

    @patch("controller.action_confirmation.Confirm.ask")
    def test_confirmation_accepted(self, mock_confirm):
        mock_confirm.return_value = True

        result = confirm_device_action(
            "BLOCK", "test-agent", self.devices
        )

        self.assertTrue(result)
        mock_confirm.assert_called_once()

    @patch("controller.action_confirmation.Confirm.ask")
    def test_confirmation_rejected(self, mock_confirm):
        mock_confirm.return_value = False

        result = confirm_device_action(
            "BLOCK", "test-agent", self.devices
        )

        self.assertFalse(result)

    def test_invalid_action(self):
        with self.assertRaises(ValueError):
            confirm_device_action(
                "DELETE", "test-agent", self.devices
            )

    def test_empty_device_list(self):
        result = confirm_device_action(
            "BLOCK", "test-agent", []
        )

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
