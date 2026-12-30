# Windows PowerShell 5.1+; read only. Use one authorized Android device.
param([string]$Package='com.playforge.playforge')
$ErrorActionPreference='Stop'
if ($Package -notmatch '^[a-zA-Z0-9_.]+$') {throw 'Invalid package'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$adb=(Get-Command adb.exe -CommandType Application).Source
$dest=Join-Path (Get-Location).Path 'android-linux-guest-review.zip'
if(Test-Path -LiteralPath $dest){throw 'Output exists. Run in a new folder.'}
$tmp=[IO.Path]::GetTempFileName()
try {
  $paths=@('run-as '+$Package+' cat files/linux-guest-review/android-linux-guest-review.zip')
  $paths+='cat /sdcard/Download/android-linux-guest-review.zip'
  foreach($arg in $paths){
    $p=New-Object Diagnostics.Process
    $p.StartInfo.FileName=$adb
    $p.StartInfo.Arguments="exec-out $arg"
    $p.StartInfo.UseShellExecute=$false
    $p.StartInfo.RedirectStandardOutput=$true
    $s=[IO.File]::Create($tmp)
    try { [void]$p.Start(); $p.StandardOutput.BaseStream.CopyTo($s); $p.WaitForExit() } finally {$s.Dispose();$p.Dispose()}
    if((Get-Item $tmp).Length -ne 15353818){continue}
    if((Get-FileHash $tmp -Algorithm SHA256).Hash -ne '435bbf3e05d5d7f48a38b0e7bfb084816d5679afbd67f718d7d039ce828792a9'){continue}
    $pins=@{
      'guest/bzImage'='83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd'
      'guest/initramfs.cpio.gz'='bc6ff688c2c39364b3cdf2b19fc9f29559ae20cb0fcf2dd4126fa76664dbc537'
      'firmware/bios-256k.bin'='ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650'
      'firmware/linuxboot.bin'='1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce'
      'firmware/linuxboot_dma.bin'='9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950'
    }
    $zip=[IO.Compression.ZipFile]::OpenRead($tmp)
    try {
      foreach($n in $pins.Keys){
        $stream=$zip.GetEntry($n).Open()
        try {if((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne $pins[$n]){throw $n}} finally {$stream.Dispose()}
      }
    } finally {$zip.Dispose()}
    [IO.File]::Copy($tmp,$dest,$false)
    Write-Output "Verified archive and 5 files: $dest"
    return
  }
  throw 'No verified readable copy. Keep app data intact. Check ADB authorization and installed package name.'
} finally {Remove-Item -LiteralPath $tmp -Force}
