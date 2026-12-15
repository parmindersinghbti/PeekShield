
import unittest

from controller.device_discovery import validate_devices


class TestDeviceDiscovery(unittest.TestCase):

    def test_valid_devices(self):
        devices = [
            {
                "device_name": "Kingston USB Drive",
                "device_instance_id": r"USBSTOR\DISK&VEN_KINGSTON"
            }
        ]

        result = validate_devices(devices)

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["device_name"],
            "Kingston USB Drive"
        )

    def test_empty_device_list(self):
        self.assertEqual(validate_devices([]), [])

    def test_invalid_device_data(self):
        devices = [
            {"device_name": "", "device_instance_id": "USBSTOR\\INVALID"},
            {"device_name": "Unknown", "device_instance_id": ""}
        ]

        self.assertEqual(validate_devices(devices), [])

    def test_non_list_input(self):
        with self.assertRaises(ValueError):
            validate_devices("invalid")


if __name__ == "__main__":
    unittest.main()
