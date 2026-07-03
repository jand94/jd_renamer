# JD Renamer

Windows-Desktop-Anwendung zum sicheren, schnellen und komfortablen Umbenennen großer Mengen von Dateien und Ordnern.

## Features

- Live-Vorschau mit farblicher Markierung (OK / Warnung / Fehler)
- Regel-Engine: Suchen/Ersetzen, Präfix/Suffix, Nummerierung, Datum, Metadaten, Zeichenbereinigung, Variablen
- Drag & Drop, Ordnerbaum, Favoriten, Laufwerke
- Validierung (Konflikte, ungültige Zeichen, Pfadlänge, Rechte)
- Dry-Run standardmäßig aktiv
- Undo mit JSON-Protokoll
- Presets (Import/Export)
- Dark Mode und Einstellungen
- Explorer-Kontextmenü-Integration
- Logging (CSV/JSON)

## Voraussetzungen

- Windows 10/11 (x64)
- Python 3.13+

## Installation (Entwicklung)

```powershell
cd c:\Projekte\jd_Renamer
.\.venv\Scripts\pip install -e ".[dev]"
```

## Starten

```powershell
.\.venv\Scripts\python -m jd_renamer
```

Mit Dateien/Ordnern aus dem Explorer:

```powershell
.\.venv\Scripts\python -m jd_renamer --paths "C:\Pfad\zu\Dateien"
```

## Explorer-Integration

```powershell
.\.venv\Scripts\python -m jd_renamer --register-shell
```

Entfernen:

```powershell
.\.venv\Scripts\python -m jd_renamer --unregister-shell
```

## Tests

```powershell
.\.venv\Scripts\pytest
```

## Build (PyInstaller)

```powershell
.\.venv\Scripts\pip install -e .
cd installer
..\.venv\Scripts\pyinstaller jd_renamer.spec
```

Der Output liegt unter `dist/JD_Renamer/`.

## Installer (Inno Setup)

Nach dem PyInstaller-Build:

1. [Inno Setup](https://jrsoftware.org/isinfo.php) installieren
2. `installer/setup.iss` kompilieren

## Projektstruktur

```
src/jd_renamer/     Anwendungscode
tests/              Unit-Tests
installer/          PyInstaller + Inno Setup
shell/              Hilfsskripte
```

## Lizenz

Privates Projekt.
