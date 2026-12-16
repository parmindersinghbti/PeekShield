
# ==========================================================
# PeekShield - Wazuh Active Response USB Controller
# Purpose: Block or unblock ONE specified USB storage device.
# Wazuh version: 4.x Active Response format
# ==========================================================

$ErrorActionPreference = "Stop"

$LogDirectory = Join-Path $env:ProgramData "PeekShield"
$LogFile = Join-Path $LogDirectory "active-response.log"

function Write-PeekShieldLog {
    param([string]$Message)

    if (!(Test-Path $LogDirectory)) {
        New-Item -ItemType Directory -Path $LogDirectory -Force |
            Out-Null
    }

    $Timestamp = (Get-Date).ToUniversalTime().ToString("o")
    Add-Content -LiteralPath $LogFile `
        -Value "$Timestamp $Message" -Encoding UTF8
}

try {
    # Wazuh sends one JSON message through standard input.
    $InputLine = [Console]::In.ReadLine()

    if ([string]::IsNullOrWhiteSpace($InputLine)) {
        throw "No Active Response JSON input received."
    }

    $Message = $InputLine | ConvertFrom-Json

    # Wazuh 4.x uses add for a stateless action.
    if ($Message.command -ne "add") {
        throw "Unsupported Wazuh command."
    }

    $Arguments = @($Message.parameters.extra_args)

    if ($Arguments.Count -lt 2) {
        throw "Expected arguments: action and device instance ID."
    }

    $Action = [string]$Arguments[0]
    $DeviceId = [string]$Arguments[1]

    if ($Action -notin @("block", "unblock")) {
        throw "Invalid action. Only block or unblock is allowed."
    }

    # Strictly restrict the operation to USB storage devices.
    if ($DeviceId -notmatch '^USBSTOR\\') {
        throw "Rejected device ID. Only USBSTOR devices are allowed."
    }

    Import-Module PnpDevice -ErrorAction Stop

    $Device = Get-PnpDevice -Class DiskDrive |
        Where-Object { $_.InstanceId -eq $DeviceId } |
        Select-Object -First 1

    if (!$Device) {
        throw "The specified USB storage device was not found."
    }

    if ($Action -eq "block") {
        Disable-PnpDevice -InstanceId $DeviceId `
            -Confirm:$false -ErrorAction Stop
    }
    else {
        Enable-PnpDevice -InstanceId $DeviceId `
            -Confirm:$false -ErrorAction Stop
    }

    Write-PeekShieldLog `
        "SUCCESS action=$Action device=$DeviceId"

    exit 0
}
catch {
    Write-PeekShieldLog "ERROR $($_.Exception.Message)"
    exit 1
}
