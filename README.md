
# PeekShield
### Centralized USB Storage Monitoring and Control

PeekShield is a cybersecurity project designed to monitor and control USB storage devices across Windows endpoints through a centralized SOC controller using Wazuh.

## Features

- Windows USB storage discovery.
- USB connection and disconnection monitoring.
- JSON endpoint reports.
- Multi-endpoint USB inventory management.
- Duplicate device detection.
- Wazuh API authentication and agent listing.
- Custom Active Response dispatch support.
- USB storage block/unblock PowerShell scripts.
- Action confirmation and audit logging.
- Automated unit tests.

## Technology Stack

- Python
- PowerShell
- Wazuh
- Windows
- Ubuntu
- Linux
- Requests
- Rich
- Keyring
- Pytest

## Requirements

- Python 3.10 or newer
- Git
- Wazuh Manager and Wazuh API
- Windows Wazuh agent for remote endpoint integration
- Administrator privileges for USB device control

## Installation

Clone the repository:

```bash
git clone https://github.com/parmindersinghbti/PeekShield.git
cd PeekShield
```

Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run tests:

```bash
python -m pytest -v
```

## Windows Endpoint Scripts

The `windows` directory contains:

- `usb_manager.ps1` — USB storage discovery.
- `usb_monitor.ps1` — USB connection monitoring.
- `usb_block.ps1` — Local USB storage blocking.
- `usb_unblock.ps1` — Local USB storage unblocking.
- `usb_remote_action.ps1` — Wazuh Active Response script.
- `usb_remote_action.cmd` — Windows launcher.

Run local block/unblock scripts from an elevated PowerShell session.

## Wazuh Integration

The controller supports Wazuh API authentication, agent discovery, and custom Active Response dispatch.

Remote USB actions require the custom command and endpoint scripts to be configured on a Windows Wazuh agent. End-to-end remote execution still needs deployment testing.

## Development Status

PeekShield is under active development.

The automated tests validate controller logic and selected script contents. Real Wazuh communication and remote Windows execution remain to be tested.

## Repository

https://github.com/parmindersinghbti/PeekShield
