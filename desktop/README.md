# Bavarian Tools — v0.1.0

Independent Windows desktop research application. Not affiliated with BMW AG.
This release is entirely offline and simulation-only. No ECU communication, FSC
generation, activation, real diagnostics, coding or restoration is implemented.

## Download or build on Windows 10/11 (64-bit)

Download the Windows executable artifact from the repository Actions tab after
the Desktop Windows build succeeds. Extract the ZIP and open BavarianTools.exe.
The executable is unsigned, so Windows may display a reputation warning.

Alternatively install 64-bit Python 3.12 from python.org, clone/download this
repository, open PowerShell in its desktop folder and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Build a standalone executable:

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

Output: desktop/dist/BavarianTools.exe. The execution policy override applies
only to that PowerShell process. Python is not needed to run the packaged app.

## Try it

1. Connect G30 simulator on Dashboard.
2. Open Vehicle, then Diagnostics and scan fictional modules.
3. Review the CarPlay compatibility checklist and unavailable coding functions.
4. Save a metadata snapshot, select it and export JSON.
5. Check Logs and change the startup simulation setting.

Data is stored in %LOCALAPPDATA%/BavarianTools/workspace.sqlite on Windows.
No telemetry or vehicle network traffic is generated. Snapshots are fictional
metadata, not restorable ECU backups. Existing root research tools are unchanged.

## Architecture

- main.py: application entrypoint
- bavarian/core.py: simulator and SQLite persistence
- bavarian/ui.py: native Qt shell and page controllers
- bavarian/theme.py: visual tokens and Qt styles
- tests/: service and offscreen Qt workflow tests
- BavarianTools.spec: PyInstaller configuration

Next milestone: independently validated read-only ENET transport behind a
separate service interface, before considering any real vehicle operations.
