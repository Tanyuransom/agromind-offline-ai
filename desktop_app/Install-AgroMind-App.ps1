$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$ico = Join-Path $root "agromind\web\static\agromind_app.ico"
$cs  = Join-Path $root "desktop_app\AgroMindDesktopApp.cs"
$exe = Join-Path $root "AgroMind-Local-AI.exe"

& $csc /nologo /target:winexe /optimize+ "/out:$exe" "/win32icon:$ico" /r:System.Windows.Forms.dll "$cs"
Write-Output "Built native Windows executable: $exe"

$wsh = New-Object -ComObject WScript.Shell
$desktopLnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "AgroMind Local AI.lnk"
$startMenuLnk = Join-Path ([Environment]::GetFolderPath("Programs")) "AgroMind Local AI.lnk"

foreach ($lnkPath in @($desktopLnk, $startMenuLnk)) {
    $sc = $wsh.CreateShortcut($lnkPath)
    $sc.TargetPath = $exe
    $sc.WorkingDirectory = $root
    $sc.IconLocation = "$ico,0"
    $sc.Description = "CSC 4121 AgroMind Local AI - 100% Offline E-Agriculture API & Search Studio"
    $sc.Save()
    Write-Output "Installed shortcut: $lnkPath"
}
