"""Windows application discovery and OS control helpers for Project AURA."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from aura.exceptions import SystemControlError


@dataclass(frozen=True)
class AppEntry:
    """Represents a discoverable desktop application."""

    name: str
    target: Path
    source: str


def default_start_menu_dirs() -> list[Path]:
    """Return common Windows Start Menu shortcut directories."""
    dirs: list[Path] = []
    program_data = os.environ.get("ProgramData")
    app_data = os.environ.get("APPDATA")

    if program_data:
        dirs.append(
            Path(program_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        )
    if app_data:
        dirs.append(
            Path(app_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        )
    return dirs


def discover_start_menu_apps(extra_dirs: list[Path] | None = None) -> list[AppEntry]:
    """Scan Start Menu directories for .lnk shortcuts."""
    if sys.platform != "win32":
        raise SystemControlError("Windows app discovery is only supported on win32.")

    scan_dirs = list(default_start_menu_dirs())
    if extra_dirs:
        scan_dirs.extend(extra_dirs)

    entries: list[AppEntry] = []
    seen: set[tuple[str, str]] = set()

    for base_dir in scan_dirs:
        if not base_dir.exists():
            continue
        for shortcut in base_dir.rglob("*.lnk"):
            name = shortcut.stem.strip()
            if not name:
                continue
            key = (name.lower(), str(shortcut.resolve()).lower())
            if key in seen:
                continue
            seen.add(key)
            entries.append(AppEntry(name=name, target=shortcut, source="start_menu"))

    entries.sort(key=lambda item: item.name.lower())
    return entries


def find_app(query: str, apps: list[AppEntry] | None = None) -> AppEntry | None:
    """Find the best matching AppEntry for a user query."""
    cleaned = query.strip().lower()
    if not cleaned:
        return None 

    catalog = apps if apps is not None else discover_start_menu_apps()

    for app in catalog: 
        if app.name.lower() == cleaned: 
            return app 

    for app in catalog:
        if app.name.lower().startswith(cleaned):
            return app 

    for app in catalog:
        if cleaned in app.name.lower():
            return app 

    return None 


def launch_app(query: str, apps: list[AppEntry] | None = None) -> AppEntry:
    """Resolve and launch a Windows application shortcut."""
    if sys.platform != "win32":
        raise SystemControlError("App launching is only supported on win32.")

    match = find_app(query, apps=apps)
    if match is None:
        raise SystemControlError(f"No installed app matched '{query}'.")

    try:
        os.startfile(match.target) # type: ignore[attr-defined]
    except OSError as exc:
        raise SystemControlError(f"Failed to launch '{match.name}': {exc}") from exc 

    return match


def toggle_mute() -> None:
    """Toggle system audio mute on Windows using the virtual mute key."""
    if sys.platform != "win32":
        raise SystemControlError("Mute control is only supported on win32.")

    ps_script = (
        "$code = '[DllImport(\"user32.dll\")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);'; "
        "$type = Add-Type -MemberDefinition $code -Name 'Win32Key' -Namespace Win32 -PassThru; "
        "$type::keybd_event(0xAD, 0, 0, [UIntPtr]::Zero); "
        "$type::keybd_event(0xAD, 0, 2, [UIntPtr]::Zero)"
    )

    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemControlError(f"Failed to toggle mute: {exc}") from exc 


def take_screenshot(output_path: Path = Path("logs/screenshot.png")) -> Path:
    """Capture the primary Windows screen to a PNG file using .NET GDI+."""
    if sys.platform != "win32":
        raise SystemControlError("Screenshot capture is only supported on win32.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    resolved = str(output_path.resolve()).replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
        "$bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$bitmap = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height; "
        "$graphics = [System.Drawing.Graphics]::FromImage($bitmap); "
        "$graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size); "
        f"$bitmap.Save('{resolved}', [System.Drawing.Imaging.ImageFormat]::Png); "
        "$graphics.Dispose(); $bitmap.Dispose()"
    )

    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemControlError(f"Failed to capture screenshot: {exc}") from exc 

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise SystemControlError(f"Screenshot file was not created: {output_path}")

    return output_path
    