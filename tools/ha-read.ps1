#requires -Version 7.0
param(
    [Parameter(Mandatory)]
    [string] $Vault,
    [Parameter(Mandatory)]
    [string] $Item,
    [string] $ApiPath = '/api/',
    [switch] $Setup
)

$ErrorActionPreference = 'Stop'
$credentialDirectory = Join-Path $env:LOCALAPPDATA 'HomeAutomationObserver'
$credentialPath = Join-Path $credentialDirectory 'onepassword-service-account.dpapi'

function Get-ServiceAccountCredential {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $form = [Windows.Forms.Form]::new()
    try {
        $form.Text = '1Password CLI - Service Account Auth Token'
        $form.ClientSize = [Drawing.Size]::new(495, 122)
        $form.StartPosition = 'CenterScreen'
        $form.TopMost = $true

        $label = [Windows.Forms.Label]::new()
        $label.Text = 'Paste the service account token to save it for this Windows user.'
        $label.SetBounds(14, 14, 465, 22)
        $inputBox = [Windows.Forms.TextBox]::new()
        $inputBox.UseSystemPasswordChar = $true
        $inputBox.SetBounds(14, 42, 465, 24)

        $confirm = [Windows.Forms.Button]::new()
        $confirm.Text = 'Save'
        $confirm.DialogResult = 'OK'
        $confirm.SetBounds(310, 80, 80, 28)
        $cancel = [Windows.Forms.Button]::new()
        $cancel.Text = 'Cancel'
        $cancel.DialogResult = 'Cancel'
        $cancel.SetBounds(399, 80, 80, 28)
        $form.Controls.AddRange(@($label, $inputBox, $confirm, $cancel))
        $form.AcceptButton = $confirm
        $form.CancelButton = $cancel
        $form.ActiveControl = $inputBox

        if ($form.ShowDialog() -ne 'OK' -or [string]::IsNullOrWhiteSpace($inputBox.Text)) {
            throw 'Service account setup cancelled.'
        }
        ConvertTo-SecureString $inputBox.Text.Trim() -AsPlainText -Force
    } finally {
        if ($inputBox) { $inputBox.Clear() }
        $form.Dispose()
    }
}

$op = (Get-Command op.exe -CommandType Application -ErrorAction SilentlyContinue).Source
if (-not $op) {
    $packages = Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Packages'
    $op = Get-ChildItem -LiteralPath $packages -Directory -Filter 'AgileBits.1Password.CLI*' -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName 'op.exe' } |
        Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
        Select-Object -First 1
}
if (-not $op) { throw 'Install 1Password CLI before using this tool.' }

$baseUri = [uri]'http://homeassistant:8123/'
$requestUri = [uri]::new($baseUri, $ApiPath)
if ($requestUri.Scheme -ne $baseUri.Scheme -or $requestUri.Authority -ne $baseUri.Authority -or
    $requestUri.UserInfo -or -not $requestUri.AbsolutePath.StartsWith('/api/', [StringComparison]::Ordinal)) {
    throw 'Specify a Home Assistant API path beginning with /api/.'
}

$previousAccount = $env:OP_SERVICE_ACCOUNT_TOKEN
if ($previousAccount) {
    $credential = ConvertTo-SecureString $previousAccount -AsPlainText -Force
} elseif ($Setup) {
    $credential = Get-ServiceAccountCredential
} elseif (Test-Path -LiteralPath $credentialPath -PathType Leaf) {
    $credential = ConvertTo-SecureString (Get-Content -LiteralPath $credentialPath -Raw).Trim()
} else {
    throw 'Initialize this Windows user with -Setup or supply OP_SERVICE_ACCOUNT_TOKEN to this process.'
}

try {
    $env:OP_SERVICE_ACCOUNT_TOKEN = [System.Net.NetworkCredential]::new('', $credential).Password
    $itemJson = & $op item get $Item --vault $Vault --format json 2>$null
    if ($LASTEXITCODE -ne 0) { throw '1Password could not read the specified vault item.' }
} finally {
    $env:OP_SERVICE_ACCOUNT_TOKEN = $previousAccount
}
$itemData = ($itemJson -join [Environment]::NewLine) | ConvertFrom-Json
$tokenPattern = '(?<![\w.-])eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+(?![\w.-])'
$tokens = @($itemData.fields | ForEach-Object {
    [regex]::Matches([string] $_.value, $tokenPattern).Value
} | Sort-Object -Unique)
Remove-Variable itemJson, itemData
if ($tokens.Count -ne 1) { throw 'Expected one Home Assistant token in the configured item.' }

$headers = @{ Authorization = 'Bearer ' + $tokens[0] }
$response = Invoke-RestMethod -Uri $requestUri -Method Get -MaximumRedirection 0 -Headers $headers -TimeoutSec 20
if ($Setup) {
    $null = [System.IO.Directory]::CreateDirectory($credentialDirectory)
    $temporaryCredential = Join-Path $credentialDirectory ([guid]::NewGuid().ToString())
    try {
        [System.IO.File]::WriteAllText($temporaryCredential, (ConvertFrom-SecureString $credential))
        [System.IO.File]::Move($temporaryCredential, $credentialPath, $true)
    } finally {
        [System.IO.File]::Delete($temporaryCredential)
    }
}
$response
