param([switch]$Rebake,[switch]$Emulator)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    if($Rebake){
        python -X utf8 forge.py
        if($LASTEXITCODE){throw 'Geometry bake failed'}
    }
    & ./gradlew.bat :app:testDebugUnitTest :app:assembleDebug --no-daemon
    if($LASTEXITCODE){throw 'Android build failed'}
    $apk=Join-Path $PSScriptRoot 'app/build/outputs/apk/debug/app-debug.apk'
    python verify_assets.py $apk
    if($LASTEXITCODE){throw 'GLB or archive validation failed'}
    python check_flights.py
    if($LASTEXITCODE){throw "Flight envelope exceeded"}
    Copy-Item -LiteralPath $apk -Destination (Join-Path $PSScriptRoot 'Solstice.apk')
    if($Emulator){
        $serial='emulator-5554'
        $model=adb -s $serial shell getprop ro.product.model
        if ($LASTEXITCODE -or $model.Trim() -ne 'swan_x86_64') {throw 'PICO emulator-5554 is unavailable. No deployment performed.'}
        pico-cli app install $apk --replace --device $serial
        if($LASTEXITCODE){throw 'Emulator install failed'}
        pico-cli app launch studio.solstice.globe --device $serial
        if($LASTEXITCODE){throw 'Emulator launch failed'}
    }
} finally {
    Pop-Location
}
