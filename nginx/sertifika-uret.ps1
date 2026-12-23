function Find-OpenSsl {
    $Komut = Get-Command openssl -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($Komut) { return $Komut.Path }
    $Adaylar = @()
    foreach ($Kok in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA)) {
        if ($Kok) {
            $Adaylar += Join-Path $Kok "Git\mingw64\bin\openssl.exe"
            $Adaylar += Join-Path $Kok "Git\usr\bin\openssl.exe"
            $Adaylar += Join-Path $Kok "Programs\Git\mingw64\bin\openssl.exe"
            $Adaylar += Join-Path $Kok "Programs\Git\usr\bin\openssl.exe"
        }
    }
    foreach ($Aday in $Adaylar) {
        if (Test-Path $Aday) { return $Aday }
    }
    return $null
}

$OpenSsl = Find-OpenSsl
if (-not $OpenSsl) {
    Write-Host "HATA: 'openssl' bulunamadi. Git for Windows'u kurun ya da openssl'i PATH'e ekleyin." -ForegroundColor Red
    exit 1
}

$CertsDizin = Join-Path $PSScriptRoot "certs"
New-Item -ItemType Directory -Force -Path $CertsDizin | Out-Null

& $OpenSsl req -x509 -newkey rsa:2048 -nodes `
    -keyout (Join-Path $CertsDizin "anahtar.pem") `
    -out (Join-Path $CertsDizin "sertifika.pem") `
    -days 365 -subj "/CN=localhost"

if ($LASTEXITCODE -ne 0) {
    Write-Host "HATA: openssl basarisiz oldu (cikis kodu: $LASTEXITCODE)." -ForegroundColor Red
    exit 1
}

Write-Host "Olusturuldu: nginx/certs/anahtar.pem, nginx/certs/sertifika.pem"
exit 0
