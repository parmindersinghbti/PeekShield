
"""
PeekShield - Wazuh Agent Manager

Loads deployment settings and securely retrieves Wazuh credentials.
Connects to the Wazuh API, retrieves agents, and dispatches
approved Active Response commands to a selected agent.
"""

import json
import os
import re
from pathlib import Path

import keyring
import requests


KEYRING_SERVICE = "PeekShield-Wazuh"


def get_config_file():
    """Return the platform-specific PeekShield configuration path."""

    if os.name == "nt":
        base = Path(os.getenv("APPDATA") or Path.home())
    else:
        base = Path(
            os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config"
        )

    return base / "peekshield" / "settings.json"


class WazuhManager:

    def __init__(self, api_url=None, username=None, password=None):

        self.token = None
        self.ca_bundle = os.getenv("WAZUH_CA_BUNDLE")
        config = {}

        if api_url is None and username is None and password is None:
            config_file = get_config_file()

            if config_file.exists():
                try:
                    with config_file.open(
                        "r", encoding="utf-8"
                    ) as file:
                        config = json.load(file)

                except (OSError, json.JSONDecodeError) as error:
                    raise RuntimeError(
                        "Could not read PeekShield configuration."
                    ) from error

        self.api_url = (
            api_url
            or config.get("api_url")
            or os.getenv("WAZUH_API_URL", "")
        ).rstrip("/")

        self.username = (
            username
            or config.get("username")
            or os.getenv("WAZUH_API_USER", "")
        )

        self.verify_ssl = config.get(
            "verify_ssl",
            os.getenv("WAZUH_VERIFY_SSL", "true").lower() == "true"
        )

        self.password = password

        if not self.password and self.username and config:
            try:
                self.password = keyring.get_password(
                    KEYRING_SERVICE,
                    self.username
                )
            except Exception as error:
                raise RuntimeError(
                    "Could not retrieve Wazuh credentials "
                    "from the OS credential manager."
                ) from error

        if not self.password:
            self.password = os.getenv("WAZUH_API_PASSWORD", "")

        if not self.api_url:
            raise ValueError(
                "Wazuh API URL is not configured. Run PeekShield setup first."
            )

        if not self.username or not self.password:
            raise ValueError(
                "Wazuh API credentials are missing. "
                "Run PeekShield setup again."
            )

        if not self.api_url.startswith("https://"):
            raise ValueError("Wazuh API must use HTTPS.")

    def get_verify_setting(self):
        """Return the configured SSL verification setting."""
        return self.ca_bundle or self.verify_ssl

    def authenticate(self):
        """Authenticate and obtain a Wazuh API token."""

        url = f"{self.api_url}/security/user/authenticate"

        response = requests.post(
            url,
            auth=(self.username, self.password),
            headers={"Content-Type": "application/json"},
            verify=self.get_verify_setting(),
            timeout=15
        )

        response.raise_for_status()

        data = response.json()
        self.token = data.get("data", {}).get("token")

        if not self.token:
            raise RuntimeError(
                "Wazuh API did not return an authentication token."
            )

        return True

    def _headers(self):
        """Return authenticated API headers."""

        if not self.token:
            self.authenticate()

        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

    def get_agents(self):
        """Retrieve Wazuh agents."""

        response = requests.get(
            f"{self.api_url}/agents",
            headers=self._headers(),
            params={"limit": 500},
            verify=self.get_verify_setting(),
            timeout=15
        )

        response.raise_for_status()

        data = response.json()
        agents = data.get("data", {}).get("affected_items", [])

        return [
            {
                "agent_id": agent.get("id"),
                "agent_name": agent.get("name"),
                "agent_ip": agent.get("ip"),
                "status": agent.get("status")
            }
            for agent in agents
        ]

    def get_active_agents(self):
        """Return only active agents."""

        return [
            agent for agent in self.get_agents()
            if agent.get("status") == "active"
        ]

    def run_active_response(self, agent_id, command, arguments):
        """
        Dispatch a configured Active Response command to one agent.

        This confirms dispatch by Wazuh, not successful execution
        on the endpoint.
        """

        agent_id = str(agent_id)

        if not re.fullmatch(r"\d{3,}", agent_id):
            raise ValueError("Invalid Wazuh agent ID.")

        if not isinstance(command, str) or not command.startswith("!"):
            raise ValueError(
                "Custom Active Response command must start with '!'."
            )

        if not isinstance(arguments, list) or not all(
            isinstance(item, str) and item
            for item in arguments
        ):
            raise ValueError(
                "Arguments must be a list of non-empty strings."
            )

        response = requests.put(
            f"{self.api_url}/active-response",
            headers=self._headers(),
            params={"agents_list": agent_id},
            json={
            "command": command,
            "arguments": arguments,
            "custom": True
            },
            verify=self.get_verify_setting(),
            timeout=20
        )

        response.raise_for_status()

        return response.json()
