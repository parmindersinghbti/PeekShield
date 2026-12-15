
"""
PeekShield - Universal Setup Wizard

Collects and validates deployment-specific Wazuh settings.
Secrets are stored through the operating system credential manager.
"""

import json
import os
import tempfile
from pathlib import Path

import keyring
import requests

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

console = Console()

APP_NAME = "PeekShield"
KEYRING_SERVICE = "PeekShield-Wazuh"


def get_config_directory():
    """Return the user's platform-specific configuration directory."""

    if os.name == "nt":
        base = Path(os.getenv("APPDATA", Path.home()))
    else:
        base = Path(
            os.getenv("XDG_CONFIG_HOME", Path.home() / ".config")
        )

    return base / "peekshield"


CONFIG_DIR = get_config_directory()
CONFIG_FILE = CONFIG_DIR / "settings.json"


class SetupWizard:

    def __init__(self):
        self.config_dir = CONFIG_DIR
        self.config_file = CONFIG_FILE

    def check_credential_backend(self):
        """Check whether a secure keyring backend is available."""

        backend = keyring.get_keyring()

        if backend.priority <= 0:
            raise RuntimeError(
                "No supported secure credential backend is available."
            )

        return backend

    def collect_configuration(self):

        console.print(
            Panel(
                "[bold cyan]PeekShield Initial Setup[/bold cyan]\n"
                "Configure your Wazuh environment.",
                border_style="cyan"
            )
        )

        api_url = Prompt.ask(
            "[cyan]Wazuh API URL[/cyan]"
        ).strip().rstrip("/")

        if not api_url.startswith("https://"):
            raise ValueError("Wazuh API must use HTTPS.")

        username = Prompt.ask(
            "[cyan]Wazuh API Username[/cyan]"
        ).strip()

        if not username:
            raise ValueError("Username cannot be empty.")

        password = Prompt.ask(
            "[cyan]Wazuh API Password[/cyan]",
            password=True
        )

        if not password:
            raise ValueError("Password cannot be empty.")

        verify_ssl = Confirm.ask(
            "Verify SSL certificates?",
            default=True
        )

        if not verify_ssl:
            console.print(
                "[bold red]Warning: Disabling SSL verification "
                "makes connections vulnerable to interception.[/bold red]"
            )

            if not Confirm.ask(
                "Continue without SSL verification?",
                default=False
            ):
                raise RuntimeError("Setup cancelled.")

        config = {
            "api_url": api_url,
            "username": username,
            "verify_ssl": verify_ssl
        }

        return config, password

    def test_connection(self, config, password):

        console.print(
            "\n[yellow]Testing Wazuh API connection...[/yellow]"
        )

        try:
            response = requests.post(
                f"{config['api_url']}/security/user/authenticate",
                auth=(config["username"], password),
                headers={"Content-Type": "application/json"},
                verify=config["verify_ssl"],
                timeout=15
            )

            response.raise_for_status()

            token = response.json().get(
                "data", {}
            ).get("token")

            if not token:
                raise RuntimeError(
                    "Wazuh API did not return an authentication token."
                )

            console.print(
                "[green]Wazuh authentication successful![/green]"
            )

            return True

        except requests.exceptions.SSLError:
            raise RuntimeError(
                "SSL verification failed. Check the server certificate."
            )

        except requests.exceptions.Timeout:
            raise RuntimeError(
                "Connection timed out. Check the server address."
            )

        except requests.exceptions.RequestException:
            raise RuntimeError(
                "Wazuh authentication failed. Check URL, credentials "
                "and network connectivity."
            )

    def save_configuration(self, config, password):

        self.check_credential_backend()

        self.config_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        old_password = keyring.get_password(
            KEYRING_SERVICE,
            config["username"]
        )

        credential_changed = False
        temporary_file = None

        try:
            keyring.set_password(
                KEYRING_SERVICE,
                config["username"],
                password
            )

            credential_changed = True

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.config_dir,
                delete=False
            ) as file:

                json.dump(config, file, indent=4)
                file.flush()
                os.fsync(file.fileno())

                temporary_file = Path(file.name)

            if os.name != "nt":
                os.chmod(temporary_file, 0o600)

            temporary_file.replace(self.config_file)

            if os.name != "nt":
                os.chmod(self.config_file, 0o600)

        except Exception:

            if temporary_file and temporary_file.exists():
                temporary_file.unlink()

            if credential_changed:
                if old_password is not None:
                    keyring.set_password(
                        KEYRING_SERVICE,
                        config["username"],
                        old_password
                    )
                else:
                    try:
                        keyring.delete_password(
                            KEYRING_SERVICE,
                            config["username"]
                        )
                    except keyring.errors.PasswordDeleteError:
                        pass

            raise

        console.print(
            "[green]Configuration saved successfully.[/green]"
        )

    def run(self):

        self.check_credential_backend()

        config, password = self.collect_configuration()

        self.test_connection(config, password)

        self.save_configuration(config, password)

        console.print(
            Panel(
                "[bold green]PeekShield setup completed![/bold green]\n"
                "Your Wazuh environment is configured.",
                border_style="green"
            )
        )

        return config


if __name__ == "__main__":

    try:
        SetupWizard().run()

    except KeyboardInterrupt:
        console.print("\n[yellow]Setup cancelled.[/yellow]")

    except Exception as error:
        console.print(
            f"\n[bold red]Setup failed: {error}[/bold red]"
        )
