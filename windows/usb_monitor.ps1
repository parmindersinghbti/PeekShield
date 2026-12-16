# ==========================================================
# PeekShield - Automatic USB Storage Monitor
# Author: Parmindersinghbti
# Purpose: Detect USB storage connection and removal.
# Safety: Read-only monitoring. No devices are modified.
# Compatible: Windows PowerShell 5.1+
# ==========================================================

param(
    [int]$PollSeconds = 2,
    [string]$OutputPath = "$PSScriptRoot\usb_events.jsonl"
)

$ErrorActionPreference = "Stop"

function Get-UsbStorageSnapshot {
    $disks = @(Get-Disk | Where-Object { $_.BusType -eq "USB" })
    $cimDisks = @(Get-CimInstance Win32_DiskDrive)

    $snapshot = @{}

    foreach ($disk in $disks) {
        $cim = $cimDisks | Where-Object {
            $_.Index -eq $disk.Number
        } | Select-Object -First 1

        $id = if ($cim -and $cim.PNPDeviceID) {
            $cim.PNPDeviceID
        } else {
            $disk.UniqueId
        }

        if ([string]::IsNullOrWhiteSpace($id)) {
            continue
        }

        $snapshot[$id] = [PSCustomObject]@{
            device_name = if ($cim) {
                $cim.Model
            } else {
                $disk.FriendlyName
            }
            device_instance_id = $id
            device_type = "USB Storage"
            interface_type = "USB"
            size_bytes = $disk.Size
            disk_number = $disk.Number
        }
    }

    return $snapshot
}

function Write-UsbEvent {
    param(
        [string]$EventType,
        [object]$Device,
        [string]$Reason
    )

    $event = [PSCustomObject]@{
        tool = "PeekShield"
        event_id = [guid]::NewGuid().ToString()
        event_type = $EventType
        event_reason = $Reason
        device = $Device
        hostname = $env:COMPUTERNAME
        timestamp = (Get-Date).ToUniversalTime().ToString("o")
    }

    $json = $event | ConvertTo-Json -Depth 6 -Compress

    Add-Content -LiteralPath $OutputPath -Value $json -Encoding UTF8
    Write-Output $json
}

try {
    $folder = Split-Path -Parent $OutputPath
    if ($folder -and !(Test-Path $folder)) {
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
    }

    Write-Host "PeekShield USB Monitor started."
    Write-Host "Checking every $PollSeconds seconds."
    Write-Host "Event log: $OutputPath"
    Write-Host "Press Ctrl+C to stop."
    Write-Host ""

    $previous = @{}
    $firstScan = $true

    while ($true) {
        try {
            $current = Get-UsbStorageSnapshot

            foreach ($id in $current.Keys) {
                if (!$previous.ContainsKey($id)) {
                    $reason = if ($firstScan) {
                        "present_at_monitor_start"
                    } else {
                        "device_connected"
                    }

                    Write-UsbEvent -EventType "connected" `
                        -Device $current[$id] -Reason $reason
                }
            }

            foreach ($id in $previous.Keys) {
                if (!$current.ContainsKey($id)) {
                    Write-UsbEvent -EventType "disconnected" `
                        -Device $previous[$id] -Reason "device_removed"
                }
            }

            $previous = $current
            $firstScan = $false
        }
        catch {
            Write-Warning "USB scan error: $($_.Exception.Message)"
        }

        Start-Sleep -Seconds $PollSeconds
    }
}
catch {
    Write-Error "PeekShield monitor failed: $($_.Exception.Message)"
    exit 1
}
