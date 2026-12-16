
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "windows"
    / "usb_remote_action.ps1"
)


def test_remote_script_exists():
    assert SCRIPT.is_file()


def test_only_allowed_actions_are_present():
    code = SCRIPT.read_text(encoding="utf-8")
    assert '@("block", "unblock")' in code


def test_usb_storage_validation_exists():
    code = SCRIPT.read_text(encoding="utf-8")
    assert r"'^USBSTOR\\'" in code


def test_device_selection_uses_exact_instance_id():
    code = SCRIPT.read_text(encoding="utf-8")
    assert "$_.InstanceId -eq $DeviceId" in code


def test_wazuh_add_command_is_required():
    code = SCRIPT.read_text(encoding="utf-8")
    assert '$Message.command -ne "add"' in code
