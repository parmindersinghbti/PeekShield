
import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

from controller.wazuh_manager import WazuhManager


class TestWazuhManager(unittest.TestCase):

    def setUp(self):
        self.config = {
            "api_url": "https://example.com:55000",
            "username": "test-user",
            "verify_ssl": True
        }

    @patch("controller.wazuh_manager.keyring.get_password")
    @patch("controller.wazuh_manager.get_config_file")
    def test_load_saved_configuration(
        self, mock_config_file, mock_get_password
    ):
        file_mock = mock_open(read_data=json.dumps(self.config))
        path_mock = MagicMock(spec=Path)
        path_mock.exists.return_value = True
        path_mock.open = file_mock

        mock_config_file.return_value = path_mock
        mock_get_password.return_value = "test-password"

        manager = WazuhManager()

        self.assertEqual(
            manager.api_url,
            self.config["api_url"]
        )
        self.assertEqual(
            manager.username,
            self.config["username"]
        )
        self.assertEqual(
            manager.password,
            "test-password"
        )
        self.assertTrue(manager.verify_ssl)

        mock_get_password.assert_called_once_with(
            "PeekShield-Wazuh",
            "test-user"
        )

    @patch("controller.wazuh_manager.keyring.get_password")
    @patch("controller.wazuh_manager.get_config_file")
    def test_missing_saved_password(
        self, mock_config_file, mock_get_password
    ):
        file_mock = mock_open(read_data=json.dumps(self.config))
        path_mock = MagicMock(spec=Path)
        path_mock.exists.return_value = True
        path_mock.open = file_mock

        mock_config_file.return_value = path_mock
        mock_get_password.return_value = None

        with self.assertRaises(ValueError):
            WazuhManager()

    def test_explicit_credentials(self):
        manager = WazuhManager(
            api_url="https://example.com:55000",
            username="test-user",
            password="test-password"
        )

        self.assertEqual(
            manager.api_url,
            "https://example.com:55000"
        )
        self.assertEqual(manager.username, "test-user")
        self.assertEqual(manager.password, "test-password")
        self.assertTrue(manager.verify_ssl)

    def test_reject_http_url(self):
        with self.assertRaises(ValueError):
            WazuhManager(
                api_url="http://example.com",
                username="test-user",
                password="test-password"
            )

    @patch("controller.wazuh_manager.get_config_file")
    def test_missing_configuration(self, mock_config_file):
        mock_config_file.return_value.exists.return_value = False

        with patch.dict(
            "os.environ",
            {
                "WAZUH_API_URL": "",
                "WAZUH_API_USER": "",
                "WAZUH_API_PASSWORD": ""
            }
        ):
            with self.assertRaises(ValueError):
                WazuhManager()


    @patch("controller.wazuh_manager.requests.post")
    def test_authentication(self, mock_post):
        manager = WazuhManager(
            api_url="https://example.com:55000",
            username="test-user",
            password="test-password"
        )

        response = MagicMock()
        response.json.return_value = {
            "data": {"token": "sample-token"}
        }
        mock_post.return_value = response

        self.assertTrue(manager.authenticate())
        self.assertEqual(manager.token, "sample-token")

    @patch("controller.wazuh_manager.requests.get")
    def test_get_agents(self, mock_get):
        manager = WazuhManager(
            api_url="https://example.com:55000",
            username="test-user",
            password="test-password"
        )

        manager.token = "sample-token"

        response = MagicMock()
        response.json.return_value = {
            "data": {
                "affected_items": [
                    {
                        "id": "001",
                        "name": "Windows-PC",
                        "ip": "192.168.1.10",
                        "status": "active"
                    },
                    {
                        "id": "002",
                        "name": "Windows-Laptop",
                        "ip": "192.168.1.11",
                        "status": "disconnected"
                    }
                ]
            }
        }
        mock_get.return_value = response

        agents = manager.get_agents()

        self.assertEqual(len(agents), 2)
        self.assertEqual(agents[0]["agent_name"], "Windows-PC")
        self.assertEqual(agents[1]["status"], "disconnected")

    @patch("controller.wazuh_manager.requests.get")
    def test_get_active_agents(self, mock_get):
        manager = WazuhManager(
            api_url="https://example.com:55000",
            username="test-user",
            password="test-password"
        )

        manager.token = "sample-token"

        response = MagicMock()
        response.json.return_value = {
            "data": {
                "affected_items": [
                    {
                        "id": "001",
                        "name": "Windows-PC",
                        "ip": "192.168.1.10",
                        "status": "active"
                    },
                    {
                        "id": "002",
                        "name": "Windows-Laptop",
                        "ip": "192.168.1.11",
                        "status": "disconnected"
                    }
                ]
            }
        }
        mock_get.return_value = response

        agents = manager.get_active_agents()

        self.assertEqual(len(agents), 1)
        self.assertEqual(agents[0]["agent_name"], "Windows-PC")

if __name__ == "__main__":
    unittest.main()

def test_active_response_dispatch(monkeypatch):
    from controller.wazuh_manager import WazuhManager

    manager = WazuhManager(
        api_url="https://localhost:55000",
        username="test-user",
        password="test-password"
    )
    manager.token = "fake-token"

    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": "Request accepted"}

    def fake_put(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse()

    monkeypatch.setattr(
        "controller.wazuh_manager.requests.put",
        fake_put
    )

    result = manager.run_active_response(
        "001",
        "!peekshield-usb",
        ["block", r"USBSTOR\DISK&VEN_TEST"]
    )

    assert result["message"] == "Request accepted"
    assert captured["url"].endswith("/active-response")
    assert captured["params"] == {"agents_list": "001"}
    assert captured["json"]["command"] == "!peekshield-usb"
    assert captured["json"]["custom"] is True
    assert captured["json"]["arguments"][0] == "block"


def test_active_response_rejects_invalid_agent():
    import pytest
    from controller.wazuh_manager import WazuhManager

    manager = WazuhManager(
        api_url="https://localhost:55000",
        username="test-user",
        password="test-password"
    )

    with pytest.raises(ValueError):
        manager.run_active_response(
            "invalid",
            "!peekshield-usb",
            ["block", r"USBSTOR\TEST"]
        )


def test_active_response_rejects_invalid_command():
    import pytest
    from controller.wazuh_manager import WazuhManager

    manager = WazuhManager(
        api_url="https://localhost:55000",
        username="test-user",
        password="test-password"
    )

    with pytest.raises(ValueError):
        manager.run_active_response(
            "001",
            "arbitrary-command",
            ["block", r"USBSTOR\TEST"]
        )
