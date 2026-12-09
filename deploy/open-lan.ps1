# Jalankan sekali sebagai Administrator agar HP di Wi-Fi yang sama bisa terhubung.
param([string]$Caddy = "$PSScriptRoot\caddy.exe")

Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
Get-NetFirewallRule -DisplayName "food.ai*" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName "food.ai HTTPS 8443" -Direction Inbound -Protocol TCP -LocalPort 8443 -Action Allow -Profile Any | Out-Null
New-NetFirewallRule -DisplayName "food.ai HTTP 8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow -Profile Any | Out-Null
if (Test-Path $Caddy) {
    New-NetFirewallRule -DisplayName "food.ai caddy.exe" -Direction Inbound -Program $Caddy -Action Allow -Profile Any | Out-Null
}
"Selesai. Buka https://<IP-LAPTOP>:8443 dari HP."
