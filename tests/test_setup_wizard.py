
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
import tempfile

from controller.setup_wizard import SetupWizard


class TestSetupWizard(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.wizard = SetupWizard()
        self.wizard.config_dir = Path(self.temp_dir.name)
        self.wizard.config_file = (
            self.wizard.config_dir / "settings.json"
        )

        self.config = {
            "api_url": "https://example.com:55000",
            "username": "test-user",
            "verify_ssl": True
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    @patch("controller.setup_wizard.requests.post")
    def test_successful_authentication(self, mock_post):

        response = MagicMock()
        response.json.return_value = {
            "data": {"token": "test-token"}
        }

        mock_post.return_value = response

        result = self.wizard.test_connection(
            self.config,
            "test-password"
        )

        self.assertTrue(result)

    @patch("controller.setup_wizard.requests.post")
    def test_missing_token(self, mock_post):

        response = MagicMock()
        response.json.return_value = {
            "data": {}
        }

        mock_post.return_value = response

        with self.assertRaises(RuntimeError):
            self.wizard.test_connection(
                self.config,
                "test-password"
            )

    @patch("controller.setup_wizard.requests.post")
    def test_authentication_failure(self, mock_post):

        import requests

        mock_post.side_effect = requests.exceptions.ConnectionError()

        with self.assertRaises(RuntimeError):
            self.wizard.test_connection(
                self.config,
                "test-password"
            )

    @patch("controller.setup_wizard.keyring.set_password")
    @patch("controller.setup_wizard.keyring.get_password")
    def test_configuration_saved(self, mock_get_password, mock_set_password):

        mock_get_password.return_value = None

        self.wizard.save_configuration(
            self.config,
            "test-password"
        )

        self.assertTrue(self.wizard.config_file.exists())

        mock_set_password.assert_called_once_with(
            "PeekShield-Wazuh",
            "test-user",
            "test-password"
        )

    @patch("controller.setup_wizard.keyring")
    def test_credential_backend_failure(self, mock_keyring):

        mock_keyring.get_keyring.return_value.priority = 0

        with self.assertRaises(RuntimeError):
            self.wizard.check_credential_backend()


if __name__ == "__main__":
    unittest.main()

