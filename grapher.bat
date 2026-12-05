@echo off
rem Lance Grapher sans laisser de fenetre de console ouverte.
cd /d "%~dp0"
start "" ".venv\Scripts\pythonw.exe" -m grapher
