# Vectorator

Vectorator is a local-first Windows desktop app for turning simple raster artwork
into SVG candidates. It supports threshold and line-art tracing through Potrace,
plus simplified-color tracing through vtracer.

The MVP keeps all source images, intermediate PNG files, SVGs, previews, and a
JSON session manifest under `~/Vectorator Projects`.

## Requirements

- Windows 10 or 11
- Python 3.11 or newer
- Potrace for black/white tracing
- vtracer for color tracing
- Inkscape is optional, for manual editing

GPU acceleration is not required. Normal processing is fully local and does not
upload artwork or require internet access.

## Install

Open PowerShell in this folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Generate the included pipeline test image:

```powershell
python tools\generate_sample.py
```

Launch the app:

```powershell
python -m app.main
```

## External tools

### Potrace

Install Potrace from its
[official site](https://potrace.sourceforge.net/) and make sure `potrace.exe`
is available on `PATH`. Restart the terminal after changing `PATH`.

Verify:

```powershell
potrace --version
```

### vtracer

Install the vtracer command-line application from its
[official repository](https://github.com/visioncortex/vtracer), commonly
through Rust/Cargo:

```powershell
cargo install vtracer
vtracer --version
```

Alternatively, place `vtracer.exe` in a folder included on `PATH`.

### Inkscape

Install Inkscape using its standard Windows installer. Vectorator checks `PATH`
and the usual `C:\Program Files\Inkscape` locations.

## Using the app

1. Drop an image onto the window or click **Open image**.
2. Vectorator creates a session and generates nine preset candidates.
3. Select a candidate to load its settings into the left panel.
4. Adjust parameters and click **Generate custom candidate**.
5. Export the selected SVG or cleaned PNG, or open the SVG in Inkscape.

When Potrace or vtracer is missing, Vectorator still creates and displays the
cleaned intermediate PNG. The candidate card explains which tool is needed.

## Architecture

- `app/ui`: PySide6 window, parameter panel, and candidate grid
- `app/processing`: preprocessing, workflows, SVG previews, and tool runners
- `app/models`: candidate and settings data
- `app/utils`: session files and external-tool detection

`app/processing/ai_cleanup.py` defines the plug-in boundary for future local AI
cleanup providers such as rembg, InSPyReNet, BiRefNet, and SAM/SAM2.

## Current MVP limits

- Tool paths are discovered from `PATH` and common Inkscape locations; a
  preferences dialog for custom executable paths is a future improvement.
- SVG preview generation uses Qt's SVG renderer.
- AI cleanup and click-guided masks are interfaces only and are not installed.
