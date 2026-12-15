
# ==========================================================
# PeekShield - USB Storage Discovery
# Author / Publisher: Parmindersinghbti
# Purpose: Discover connected USB storage devices.
# Safety: Discovery only. No devices are modified.
# ==========================================================

$ErrorActionPreference = "Stop"

try {

    # Retrieve disk information from Windows.
    $disks = Get-CimInstance -ClassName Win32_DiskDrive

    # Keep only USB-connected storage devices.
    $devices = @(
        foreach ($disk in $disks) {

            if ($disk.InterfaceType -ne "USB") {
                continue
            }

            if ([string]::IsNullOrWhiteSpace($disk.PNPDeviceID)) {
                continue
            }

            [PSCustomObject]@{
                device_name        = $disk.Model
                device_instance_id = $disk.PNPDeviceID
                interface_type     = $disk.InterfaceType
                media_type         = $disk.MediaType
                device_type        = "USB Storage"
                detection_status   = "Connected"
                size_bytes         = $disk.Size
            }
        }
    )

    # Create structured discovery response.
    $result = [PSCustomObject]@{
        tool         = "PeekShield"
        author       = "Parmindersinghbti"
        status       = "success"
        device_count = $devices.Count
        devices      = $devices
        timestamp    = (Get-Date).ToUniversalTime().ToString("o")
    }

    # Return JSON for the controller.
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
