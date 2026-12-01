$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$sdk = Join-Path $env:TEMP 'androidsdk'
$androidJar = Join-Path $sdk 'p\android-35\android.jar'
$bt = Join-Path $sdk 'bt\android-15'
$aapt2 = Join-Path $bt 'aapt2.exe'
$d8 = Join-Path $bt 'd8.bat'
$zipalign = Join-Path $bt 'zipalign.exe'
$apksigner = Join-Path $bt 'apksigner.bat'

foreach ($p in @($androidJar, $aapt2, $d8, $zipalign, $apksigner)) {
    if (-not (Test-Path $p)) { throw "missing tool: $p" }
}

$build = Join-Path $root 'build'
if (Test-Path $build) { Remove-Item $build -Recurse -Force }
New-Item -ItemType Directory -Force $build, "$build\classes", "$build\dex", "$build\gen" | Out-Null

Write-Host '[1/6] aapt2 compile resources'
& $aapt2 compile --dir (Join-Path $root 'res') -o "$build\res.zip"
if ($LASTEXITCODE -ne 0) { throw 'aapt2 compile failed' }

Write-Host '[2/6] aapt2 link (manifest + assets)'
& $aapt2 link -o "$build\app-unsigned.apk" -I $androidJar `
    --manifest (Join-Path $root 'AndroidManifest.xml') `
    -R "$build\res.zip" `
    --auto-add-overlay `
    --java "$build\gen" `
    --min-sdk-version 24 --target-sdk-version 34 `
    --version-code 17 --version-name '3.0'
if ($LASTEXITCODE -ne 0) { throw 'aapt2 link failed' }

Write-Host '[3/6] javac'
$srcs = @(Get-ChildItem (Join-Path $root 'src') -Recurse -Filter *.java | ForEach-Object { $_.FullName })
$srcs += @(Get-ChildItem "$build\gen" -Recurse -Filter *.java | ForEach-Object { $_.FullName })
& javac -encoding UTF-8 --release 11 -classpath $androidJar -d "$build\classes" @srcs
if ($LASTEXITCODE -ne 0) { throw 'javac failed' }
& jar cf "$build\classes.jar" -C "$build\classes" .
if ($LASTEXITCODE -ne 0) { throw 'jar failed' }

Write-Host '[4/6] d8 dex'
& cmd /c "`"$d8`" --release --min-api 24 --lib `"$androidJar`" --output `"$build\dex`" `"$build\classes.jar`""
if ($LASTEXITCODE -ne 0) { throw 'd8 failed' }
if (-not (Test-Path "$build\dex\classes.dex")) { throw 'classes.dex not produced' }

Write-Host '[5/6] add dex + site assets'
& python (Join-Path $root 'add_payload.py') "$build\app-unsigned.apk" "$build\dex\classes.dex" (Join-Path $root 'assets')
if ($LASTEXITCODE -ne 0) { throw 'add payload failed' }
& $zipalign -f -p 4 "$build\app-unsigned.apk" "$build\app-aligned.apk"
if ($LASTEXITCODE -ne 0) { throw 'zipalign failed' }

Write-Host '[6/6] sign'
$ks = Join-Path $root 'akni-release.jks'
if (-not (Test-Path $ks)) {
    & keytool -genkeypair -v -keystore $ks -alias akni -keyalg RSA -keysize 2048 `
        -validity 10000 -storepass akni2026 -keypass akni2026 `
        -dname 'CN=ArkStory, OU=Offline Reader, O=Personal, L=Local, S=Local, C=CN'
    if ($LASTEXITCODE -ne 0) { throw 'keytool failed' }
}
$out = Join-Path $root 'build\akni-story.apk'
& $apksigner sign --ks $ks --ks-pass pass:akni2026 --key-pass pass:akni2026 --out $out "$build\app-aligned.apk"
if ($LASTEXITCODE -ne 0) { throw 'apksigner failed' }
& $apksigner verify --print-certs $out
if ($LASTEXITCODE -ne 0) { throw 'apksigner verify failed' }

$size = [math]::Round((Get-Item $out).Length / 1MB, 1)
Write-Host "DONE: $out ($size MB)"
