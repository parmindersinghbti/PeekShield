# PeekShield
### Centralized USB Storage Monitoring and Control

PeekShield is a cybersecurity project designed to help SOC teams monitor USB storage devices across Windows endpoints using a centralized controller and Wazuh.

## Features
- Windows USB storage discovery using PowerShell.
- JSON-based endpoint reports.
- Report validation and importing.
- Multi-endpoint USB inventory.
- Duplicate device detection.
- Wazuh API setup wizard.
- Secure credential storage using Python Keyring.
- Wazuh agent listing.
- Action confirmation interface.
- Audit logging foundation.
- Automated unit tests.

## Technology Stack
- Python
- PowerShell
- Wazuh
- Windows
- Kali Linux
- Ubuntu
- Requests
- Rich
- Keyring

## Installation

Requirements: Python 3.10+, Git.

```bash
git clone https://github.com/YOUR_USERNAME/PeekShield.git
cd PeekShield
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
