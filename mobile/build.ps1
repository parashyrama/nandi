$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$sdk="$env:LOCALAPPDATA\Android\Sdk"
$bt="$sdk\build-tools\36.0.0"
$jar="$sdk\platforms\android-35\android.jar"
function Invoke-BuildStep($exe) {
    & $exe @args
    if ($LASTEXITCODE -ne 0) { throw "$exe failed" }
}
New-Item -ItemType Directory -Force out/classes | Out-Null
# Only the public desktop certificate fingerprint and private LAN address are packaged.
$python=if($env:NANDI_BUILD_PYTHON){$env:NANDI_BUILD_PYTHON}else{"..\.venv\Scripts\python.exe"}
& $python -c "import ssl,hashlib,base64,pathlib,sys;sys.path.insert(0,'..');from genie_assistant.memory.mobile_link import lan_address;cert=ssl.PEM_cert_to_DER_cert(pathlib.Path('../data/mobile-link/desktop.crt').read_text());pathlib.Path('out/endpoint.txt').write_text(lan_address()+'.'+base64.urlsafe_b64encode(hashlib.sha256(cert).digest()[:16]).decode().rstrip('='))"
if ($LASTEXITCODE -ne 0) { throw "Desktop certificate required" }
$endpoint=Get-Content out/endpoint.txt
if (!$endpoint) { throw "Desktop certificate required" }
('package org.nandi.voice; final class Desktop { static final String ADDRESS="' + $endpoint + '"; }') | Set-Content out/Desktop.java -Encoding ascii
Invoke-BuildStep javac --release 8 -classpath $jar -d out/classes Main.java out/Desktop.java
Invoke-BuildStep jar cf out/code.jar -C out/classes .
Invoke-BuildStep java -cp "$bt\lib\d8.jar" com.android.tools.r8.D8 --lib $jar --min-api 26 --output out out/code.jar
Invoke-BuildStep "$bt\aapt2.exe" compile --dir res -o out/icons.zip
Invoke-BuildStep "$bt\aapt2.exe" link out/icons.zip -I $jar --manifest AndroidManifest.xml -A assets -o out/raw.apk
Invoke-BuildStep jar --update --file out/raw.apk -C out classes.dex
Invoke-BuildStep "$bt\zipalign.exe" -f 4 out/raw.apk out/aligned.apk
$signer="$bt\lib\apksigner.jar"
Invoke-BuildStep java -jar $signer sign --ks "$HOME\.android\debug.keystore" --ks-pass pass:android --out out/NandiVoice.apk out/aligned.apk
Invoke-BuildStep java -jar $signer verify --verbose out/NandiVoice.apk
