
"""
PeekShield - USB Device Discovery

Receives USB storage device information from Windows agents,
validates it, and displays a numbered selection list.

This module does not disable or enable any devices.
"""

from rich.console import Console
from rich.table import Table

console = Console()


def validate_devices(devices):
    """Validate the device information received from an agent."""

    if not isinstance(devices, list):
        raise ValueError("Device data must be a list.")

    validated = []

    for device in devices:
        if not isinstance(device, dict):
            continue

        name = device.get("device_name")
        instance_id = device.get("device_instance_id")

        if not isinstance(name, str) or not name.strip():
            continue

        if not isinstance(instance_id, str) or not instance_id.strip():
            continue

        validated.append({
            "device_name": name.strip(),
            "device_instance_id": instance_id.strip()
        })

    return validated


def display_devices(devices):
    """Display validated USB storage devices."""

    devices = validate_devices(devices)

    if not devices:
        console.print(
            "\n[yellow]No USB storage devices found.[/yellow]"
        )
        return

    table = Table(
        title="Connected USB Storage Devices",
        border_style="cyan"
    )

    table.add_column("No.", style="bold yellow", justify="center")
    table.add_column("Device Name", style="white")
    table.add_column("Device Instance ID", style="dim")

    for number, device in enumerate(devices, start=1):
        table.add_row(
            str(number),
            device["device_name"],
            device["device_instance_id"]
        )

    console.print(table)


def select_devices(devices, maximum=5):
    """Allow selection of up to five devices by number."""

    devices = validate_devices(devices)

    if not devices:
        console.print("[yellow]No devices available to select.[/yellow]")
        return []

    display_devices(devices)

    selected_input = console.input(
        f"\n[bold cyan]Select device numbers (1-{len(devices)}, "
        "comma-separated): [/bold cyan]"
    )

    try:
        selected_numbers = [
            int(value.strip())
            for value in selected_input.split(",")
        ]
    except ValueError:
        console.print("[red]Invalid selection.[/red]")
        return []

    if len(selected_numbers) > maximum:
        console.print(
            f"[red]You can select a maximum of {maximum} devices.[/red]"
        )
        return []

    if len(set(selected_numbers)) != len(selected_numbers):
        console.print("[red]Duplicate selections are not allowed.[/red]")
        return []

    if any(number < 1 or number > len(devices)
           for number in selected_numbers):
        console.print("[red]One or more device numbers are invalid.[/red]")
        return []

    return [devices[number - 1] for number in selected_numbers]
