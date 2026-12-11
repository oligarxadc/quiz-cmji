# Trimite corpul HTML al unei ediții prin Outlook (clasic), către adresa din config.json.
# Rulare:  powershell -ExecutionPolicy Bypass -File scripts\send_mail.ps1 -Id <videoId> -Subject "..."
# Cu -Draft, mailul se salvează în Ciorne în loc să fie trimis.
param(
  [Parameter(Mandatory)] [string]$Id,
  [Parameter(Mandatory)] [string]$Subject,
  [switch]$Draft
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$cfg  = Get-Content (Join-Path $root 'config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$body = Get-Content (Join-Path $root "mail\$Id.html") -Raw -Encoding UTF8

$ol   = New-Object -ComObject Outlook.Application
$mail = $ol.CreateItem(0)
$mail.To = $cfg.mail_to
$mail.Subject = $Subject
$mail.HTMLBody = $body
if ($Draft) { $mail.Save(); "Saved to Drafts: $Subject" }
else { $mail.Send(); "Sent to $($cfg.mail_to): $Subject" }
