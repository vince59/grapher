# Construit dist\Grapher.exe (un seul fichier, sans console).
# Usage : .\build_exe.ps1   (depuis n'importe quel terminal)
Set-Location $PSScriptRoot

# Le Python du projet (.venv) s'il existe : celui du système n'a pas les modules
# (PySide6, sympy, OpenGL…) et donnerait un exécutable incomplet.
$venv = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Path $venv) {
    $python = $venv
} else {
    $python = "python"
    Write-Warning "Pas de .venv : utilisation du Python du système, qui doit avoir les modules du projet."
}
Write-Host "Python : $python"

& $python -m pip install -q --disable-pip-version-check pyinstaller
if ($LASTEXITCODE) { exit $LASTEXITCODE }

& $python -m PyInstaller `
    --noconfirm --clean `
    --onefile --windowed `
    --name Grapher `
    --paths . `
    --add-data "grapher/cours;grapher/cours" `
    --collect-submodules pyqtgraph `
    --collect-data pyqtgraph `
    --collect-data ziamath `
    --collect-data ziafont `
    --collect-data latex2mathml `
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
