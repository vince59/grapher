# Construit dist\Grapher.exe (un seul fichier, sans console).
# Usage : .\build_exe.ps1   (depuis le venv du projet)
Set-Location $PSScriptRoot

python -m pip install -q --disable-pip-version-check pyinstaller
if ($LASTEXITCODE) { exit $LASTEXITCODE }

python -m PyInstaller `
    --noconfirm --clean `
    --onefile --windowed `
    --name Grapher `
    --paths . `
    --add-data "grapher/cours;grapher/cours" `
    --collect-submodules pyqtgraph `
    --collect-data pyqtgraph `
    --hidden-import OpenGL.platform.win32 `
    grapher/__main__.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }

Write-Host "Exécutable : $PSScriptRoot\dist\Grapher.exe"

# Copie sur le Bureau (GetFolderPath suit aussi un Bureau déplacé dans OneDrive).
$desktop = [Environment]::GetFolderPath("Desktop")
try {
    Copy-Item "$PSScriptRoot\dist\Grapher.exe" $desktop -Force -ErrorAction Stop
} catch {
    Write-Error "Copie sur le Bureau impossible (Grapher.exe y est-il ouvert ?) : $_"
    exit 1
}
Write-Host "Copié sur le Bureau : $desktop\Grapher.exe"
