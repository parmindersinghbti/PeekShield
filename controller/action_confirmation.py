
"""
PeekShield - Action Confirmation
Author / Publisher: Parmindersinghbti

Displays selected USB devices and requires explicit
confirmation before a future block or unblock operation.
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Confirm

console = Console()


def confirm_device_action(action, agent_name, devices):
    """Show device details and request user confirmation."""

    if action not in ("BLOCK", "UNBLOCK"):
        raise ValueError("Unsupported action.")

    if not isinstance(agent_name, str) or not agent_name.strip():
        raise ValueError("Agent name is required.")

    if not isinstance(devices, list) or not devices:
        console.print("[yellow]No devices selected.[/yellow]")
        return False

    table = Table(title="PeekShield Action Review", border_style="cyan")
    table.add_column("No.", style="bold yellow", justify="center")
    table.add_column("Device Name", style="white")
    table.add_column("Device Instance ID", style="dim")

    for number, device in enumerate(devices, start=1):
        if not isinstance(device, dict):
            raise ValueError("Invalid device information.")

        name = device.get("device_name")
        instance_id = device.get("device_instance_id")

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Device name is missing.")

        if not isinstance(instance_id, str) or not instance_id.strip():
            raise ValueError("Device instance ID is missing.")

        table.add_row(str(number), name, instance_id)

    console.print()
    console.print(
        Panel(
            f"[bold cyan]Action:[/bold cyan] {action}\n"
            f"[bold cyan]Target agent:[/bold cyan] {agent_name}\n"
            f"[bold cyan]Device count:[/bold cyan] {len(devices)}",
            title="PeekShield Confirmation",
            border_style="yellow",
        )
    )

    console.print(table)

    return Confirm.ask(
        f"\n[bold yellow]Confirm {action} for these devices?[/bold yellow]",
        default=False,
    )

