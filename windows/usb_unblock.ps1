# PeekShield - Unblock one USB storage device
# Requires Administrator privileges.

$ErrorActionPreference = "Stop"

try {
    $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (!$admin) { throw "Run PowerShell as Administrator." }

    Import-Module PnpDevice -ErrorAction Stop

    $devices = @(Get-PnpDevice -Class DiskDrive | Where-Object {
        $_.InstanceId -like 'USBSTOR\*'
    })

    if ($devices.Count -eq 0) { throw "No USB storage devices found." }

    for ($i = 0; $i -lt $devices.Count; $i++) {
        Write-Host "$i. $($devices[$i].FriendlyName) [$($devices[$i].Status)]"
    }

    $choice = Read-Host "Enter device number to UNBLOCK"
    $index = -1
    if (![int]::TryParse($choice, [ref]$index) -or $index -lt 0 -or $index -ge $devices.Count) {
        throw "Invalid device selection."
    }

    $device = $devices[$index]
    Enable-PnpDevice -InstanceId $device.InstanceId -Confirm:$false -ErrorAction Stop

    [PSCustomObject]@{
        tool = "PeekShield"
        action = "unblock"
        status = "success"
        device = $device.FriendlyName
        instance_id = $device.InstanceId
        timestamp = (Get-Date).ToUniversalTime().ToString("o")
    } | ConvertTo-Json -Depth 4
}
catch {
    [PSCustomObject]@{
        tool = "PeekShield"
        action = "unblock"
        status = "error"
        message = $_.Exception.Message
    } | ConvertTo-Json
    exit 1
}
