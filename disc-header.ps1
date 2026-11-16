# Preserve the local boot program while supplying this disc's Saturn header.
$ErrorActionPreference = 'Stop'
$boot = [IO.File]::ReadAllBytes("$PSScriptRoot\..\..\Compiler\COMMON\IP.BIN")
function Set-HeaderField([int]$Offset, [int]$Length, [string]$Value) {
    $field = [Text.Encoding]::ASCII.GetBytes($Value.PadRight($Length))
    [Array]::Copy($field, 0, $boot, $Offset, $Length)
}
Set-HeaderField 0x10 16 'SEGA HOMEBREW'
Set-HeaderField 0x20 10 'HB-DSS001'
Set-HeaderField 0x2a 6 'V0.100'
Set-HeaderField 0x30 8 '20261115'
Set-HeaderField 0x60 112 'DESERT STRIKE SATURN'
[IO.File]::WriteAllBytes("$PSScriptRoot\build\boot.bin", $boot)
