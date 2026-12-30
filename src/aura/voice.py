"""Neural speech synthesis and playback wrapper for Project AURA."""

from __future__ import annotations

import asyncio
import re
import subprocess
import sys
from datetime import datetime
from email.mime import audio
from pathlib import Path

import edge_tts

from aura.exceptions import AuraError, NetworkError, SystemControlError


def normalize_spoken_text(text: str) -> str:
    """Adjust brand pronunciation slightly for neural TTS engines."""
    return re.sub(r"\bAURA\b", "Aura", text.strip())


def build_greeting(now: datetime | None = None) -> str:
    """Return a calm, time-aware greeting."""
    current = now or datetime.now()
    hour = current.hour
    if 5 <= hour < 12:
        period = "Good morning"
    elif 12 <= hour < 17:
        period = "Good afternoon"
    elif 17 <= hour < 22:
        period = "Good evening"
    else:
        period = "Burning the midnight oil"
    return f"{period}. Aura is online and ready."


def play_audio_file(audio_path: Path, timeout_seconds: int = 20) -> None:
    """Play an MP3 file using Windows WPF MediaPlayer and wait for completion."""
    if not audio_path.exists() or audio_path.stat().st_size == 0:
        raise SystemControlError(f"Audio file missing or empty: {audio_path}")

    if sys.platform != "win32":
        raise SystemControlError(f"Native audio playback not implemented for {sys.platform}.")

    resolved = str(audio_path.resolve()).replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName PresentationCore; "
        "$player = New-Object System.Windows.Media.MediaPlayer; "
        f"$player.Open([Uri]::new('{resolved}')); "
        "$deadline = (Get-Date).AddSeconds(5); "
        "while (-not $player.NaturalDuration.HasTimeSpan -and (Get-Date) -lt $deadline) { "
        "  Start-Sleep -Milliseconds 100 "
        "}; "
        "$player.Play(); "
        "$durationMs = if ($player.NaturalDuration.HasTimeSpan) { "
        "  [Math]::Min([int]$player.NaturalDuration.TimeSpan.TotalMilliseconds + 500, "
        + str(timeout_seconds * 1000)
        + ") "
        "} else { "
        + str(timeout_seconds * 1000)
        + " }; "
        "Start-Sleep -Milliseconds ([Math]::Max($durationMs, 1000)); "
        "$player.Stop(); "
        "$player.Close()"
    )

    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            check=True,
            capture_output=True,
            text=True,
            timeout=timeout_seconds + 8,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemControlError(f"Failed to play audio file '{audio_path}': {exc}") from exc


class VoiceEngine:
    """Synthesizes and plays text using edge-tts."""

    def __init__(
        self,
        voice: str = "en-IN-NeerjaNeural",
        rate: str = "+0%",
        pitch: str = "+0Hz",
    ) -> None:

        self.voice = voice

        self.rate = rate

        self.pitch = pitch

    async def _synthesize_async(self, text: str, output_path: Path) -> Path:

        spoken_text = normalize_spoken_text(text)

        if not spoken_text:
            raise AuraError("Cannot synthesize empty text.")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        communicate = edge_tts.Communicate(
            text=spoken_text,
            voice=self.voice,
            rate=self.rate,
            pitch=self.pitch,
        )

        try:
            await communicate.save(str(output_path))

        except Exception as exc:  # edge-tts raises varied client/network errors
            raise NetworkError(f"Speech synthesis failed: {exc}") from exc

        if not output_path.exists() or output_path.stat().st_size == 0:
            raise NetworkError("edge-tts produced an empty audio file.")

        return output_path


    def synthesize_to_file(self, text: str, output_path: Path) -> Path:
        """Synthesize text to an MP3 file from synchronous code."""

        try:
            asyncio.get_running_loop()

        except RuntimeError:
            return asyncio.run(self._synthesize_async(text, output_path))

        raise AuraError("synthesize_to_file() cannot run inside an active event loop.")


    def speak(self, text: str, output_path: Path = Path("logs/speech_latest.mp3")) -> Path:
        """Synthesize text and immediately play it."""
        saved_path = self.synthesize_to_file(text, output_path)
        play_audio_file(saved_path)
        return saved_path

