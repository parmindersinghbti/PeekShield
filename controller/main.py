
import json
from pathlib import Path

import requests
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt

from controller.setup_wizard import SetupWizard, CONFIG_FILE
from controller.wazuh_manager import WazuhManager
from controller.device_inventory import load_inventory
from controller.report_import import import_report, REPORTS_DIR

console = Console()


# Simulated agents for demonstration only.
DEMO_AGENTS = [
    {
        "agent_id": "001",
        "agent_name": "Windows-PC",
        "agent_ip": "192.0.2.10",
        "status": "active",
    },
    {
        "agent_id": "002",
        "agent_name": "Windows-Laptop",
        "agent_ip": "192.0.2.20",
        "status": "active",
    },
    {
        "agent_id": "003",
        "agent_name": "Test-Endpoint",
        "agent_ip": "192.0.2.30",
        "status": "disconnected",
    },
]


def show_banner():
    console.clear()
    console.print(
        Panel(
            "[bold cyan]PeekShield[/bold cyan]\n"
            "[white]Centralized USB Storage Control System[/white]\n"
            "[dim]Wazuh-powered endpoint management[/dim]\n"
            "[bold yellow]Author / Publisher: Parmindersinghbti[/bold yellow]",
            border_style="cyan",
            padding=(1, 4),
        )
    )


def is_configured():
    """Check whether a saved Wazuh configuration exists."""

    if not CONFIG_FILE.exists():
        return False

    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as file:
            config = json.load(file)

        required_fields = ("api_url", "username", "verify_ssl")

        return all(
            config.get(field) not in (None, "")
            for field in required_fields
        )

    except (OSError, json.JSONDecodeError):
        return False


def run_setup():
    """Launch the Wazuh setup wizard."""

    try:
        SetupWizard().run()
        return True

    except KeyboardInterrupt:
        console.print("\n[yellow]Setup cancelled.[/yellow]")
        return False

    except Exception as error:
        console.print(
            f"\n[bold red]Setup failed: {error}[/bold red]"
        )
        return False


def display_agents(agents, demo=False):
    """Display agent information in a table."""

    if demo:
        console.print(
            Panel(
                "[bold yellow]DEMO MODE[/bold yellow]\n"
                "These are simulated agents, not real Wazuh endpoints.\n"
                "No network connection or endpoint action is performed.",
                border_style="yellow",
            )
        )

    if not agents:
        console.print("\n[yellow]No agents found.[/yellow]")
        return

    table = Table(
        title="Wazuh Registered Agents" if not demo else "Simulated Agents",
        border_style="cyan",
    )

    table.add_column("Agent ID", style="bold yellow")
    table.add_column("Agent Name", style="white")
    table.add_column("IP Address", style="cyan")
    table.add_column("Status", style="green")

    for agent in agents:
        table.add_row(
            str(agent.get("agent_id") or "N/A"),
            str(agent.get("agent_name") or "Unknown"),
            str(agent.get("agent_ip") or "N/A"),
            str(agent.get("status") or "Unknown"),
        )

    console.print(table)
    console.print(f"\n[green]Total agents displayed: {len(agents)}[/green]")


def view_demo_agents():
    display_agents(DEMO_AGENTS, demo=True)


def view_real_agents():
    """Retrieve agents from the real Wazuh Manager."""

    if not is_configured():
        console.print(
            "\n[yellow]Wazuh is not configured yet. "
            "Choose Configure Wazuh first.[/yellow]"
        )
        return

    console.print("\n[yellow]Connecting to Wazuh Manager...[/yellow]")

    try:
        manager = WazuhManager()
        agents = manager.get_agents()
        display_agents(agents)

    except requests.exceptions.RequestException as error:
        status_code = getattr(
            getattr(error, "response", None),
            "status_code",
            None,
        )

        if status_code:
            console.print(
                f"\n[bold red]Wazuh API request failed "
                f"(HTTP {status_code}).[/bold red]"
            )
        else:
            console.print(
                "\n[bold red]Could not connect to Wazuh. "
                "Check the server address and network connection.[/bold red]"
            )

    except Exception as error:
        console.print(
            f"\n[bold red]Could not retrieve agents: {error}[/bold red]"
        )


def view_usb_inventory():
    """Display locally stored USB discovery reports."""

    try:
        inventory = load_inventory()
        agents = inventory.get("agents", [])

        console.print(
            Panel(
                "[bold cyan]USB Device Inventory[/bold cyan]\n"
                "Displays the latest locally stored discovery reports.\n"
                "[yellow]This is not live Wazuh data yet.[/yellow]",
                border_style="cyan",
            )
        )

        if not agents:
            console.print(
                "\n[yellow]No USB discovery reports are stored yet.[/yellow]"
            )
            return

        for agent in agents:
            table = Table(
                title=(
                    f"{agent.get('agent_name', 'Unknown Agent')} "
                    f"({agent.get('agent_id', 'N/A')})"
                ),
                border_style="cyan",
            )

            table.add_column("No.", justify="center")
            table.add_column("Device Name")
            table.add_column("Device Instance ID")
            table.add_column("Type")

            devices = agent.get("devices", [])

            for number, device in enumerate(devices, start=1):
                table.add_row(
                    str(number),
                    str(device.get("device_name", "Unknown")),
                    str(device.get("device_instance_id", "N/A")),
                    str(device.get("device_type", "Unknown")),
                )

            if not devices:
                table.add_row("-", "No USB storage detected", "-", "-")

            console.print(table)
            console.print(
                f"[dim]Last updated: "
                f"{agent.get('last_updated', 'Unknown')}[/dim]"
            )

    except Exception as error:
        console.print(
            f"\n[bold red]Could not load USB inventory: {error}[/bold red]"
        )


def import_all_reports():
    """Import all JSON reports from the reports folder."""

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    report_files = sorted(REPORTS_DIR.glob("*_report.json"))

    if not report_files:
        console.print("\n[yellow]No report files found.[/yellow]")
        return

    successful = 0
    failed = 0

    console.print(
        f"\n[cyan]Found {len(report_files)} report file(s).[/cyan]"
    )

    for report_path in report_files:
        try:
            result = import_report(report_path)

            console.print(
                f"[green]Imported:[/green] {report_path.name} "
                f"({result['agent_name']}, "
                f"{result['device_count']} USB device(s))"
            )
            successful += 1

        except Exception as error:
            console.print(
                f"[red]Failed:[/red] {report_path.name} - {error}"
            )
            failed += 1

    console.print(
        f"\n[bold cyan]Import summary[/bold cyan]\n"
        f"[green]Successful: {successful}[/green]\n"
        f"[red]Failed: {failed}[/red]"
    )


def main_menu():
    while True:
        show_banner()

        table = Table(title="Main Menu", border_style="cyan")
        table.add_column("Option", style="bold yellow", justify="center")
        table.add_column("Action", style="white")

        table.add_row("1", "Demo Mode - View Simulated Agents")
        table.add_row("2", "View Real Wazuh Agents")
        table.add_row("3", "View USB Device Inventory")
        table.add_row("4", "Import All Endpoint Reports")
        table.add_row("5", "Block USB Storage (Not Implemented)")
        table.add_row("6", "Unblock USB Storage (Not Implemented)")
        table.add_row("7", "Configure / Reconfigure Wazuh")
        table.add_row("8", "Exit")

        console.print(table)

        choice = Prompt.ask(
            "\n[bold cyan]Select an option[/bold cyan]",
            choices=["1", "2", "3", "4", "5", "6", "7", "8"],
        )

        if choice == "1":
            view_demo_agents()

        elif choice == "2":
            view_real_agents()

        elif choice == "3":
            view_usb_inventory()

        elif choice == "4":
            import_all_reports()

        elif choice == "5":
            console.print(
                "\n[yellow]USB blocking is not implemented yet.[/yellow]"
            )

        elif choice == "6":
            console.print(
                "\n[yellow]USB unblocking is not implemented yet.[/yellow]"
            )

        elif choice == "7":
            if run_setup():
                console.print(
                    "\n[green]Wazuh configuration updated.[/green]"
                )

        elif choice == "8":
            console.print(
                "\n[bold cyan]Exiting PeekShield. Goodbye![/bold cyan]"
            )
            break

        if choice != "8":
            Prompt.ask("\nPress Enter to return to menu", default="")


if __name__ == "__main__":
    try:
        main_menu()

    except KeyboardInterrupt:
        console.print("\n[yellow]PeekShield closed.[/yellow]")
