
# ==========================================================
# PeekShield - USB Storage Discovery
# Author: Parmindersinghbti
# Purpose: Discover connected USB storage devices.
# Safety: Read-only. No devices are modified.
# ==========================================================

$ErrorActionPreference = "Stop"

try {
    # Find USB storage disks, including UASP devices.
    $disks = @(Get-Disk | Where-Object {
        $_.BusType -eq "USB"
    })

    $cimDisks = @(Get-CimInstance -ClassName Win32_DiskDrive)

    $devices = @(
        foreach ($disk in $disks) {

            $cimDisk = $cimDisks |
                Where-Object { $_.Index -eq $disk.Number } |
                Select-Object -First 1

            $instanceId = $null

            if ($cimDisk -and $cimDisk.PNPDeviceID) {
                $instanceId = $cimDisk.PNPDeviceID
            }
            elseif ($disk.UniqueId) {
                $instanceId = $disk.UniqueId
            }

            if ([string]::IsNullOrWhiteSpace($instanceId)) {
                continue
            }

            [PSCustomObject]@{
                device_name        = if ($cimDisk) {
                    $cimDisk.Model
                } else {
                    $disk.FriendlyName
                }

                device_instance_id = $instanceId
                interface_type     = "USB"

                media_type         = if ($cimDisk) {
                    $cimDisk.MediaType
                } else {
                    "Unknown"
                }

                device_type        = "USB Storage"
                detection_status   = "Connected"
                size_bytes         = $disk.Size
                disk_number        = $disk.Number
            }
        }
    )

    $result = [PSCustomObject]@{
        tool         = "PeekShield"
        author       = "Parmindersinghbti"
        status       = "success"
        device_count = $devices.Count
        devices      = $devices
        timestamp    = (Get-Date).ToUniversalTime().ToString("o")
    }

    $result | ConvertTo-Json -Depth 5
    exit 0
}
catch {
    $errorResult = [PSCustomObject]@{
        tool      = "PeekShield"
        status    = "error"
        message   = $_.Exception.Message
        timestamp = (Get-Date).ToUniversalTime().ToString("o")
    }

    $errorResult | ConvertTo-Json -Depth 5
    exit 1
}
