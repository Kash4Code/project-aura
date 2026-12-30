"""Project AURA core package."""

from aura.exceptions import AuraError, ConfigError, NetworkError, SystemControlError
from aura.logging_config import setup_logging
from aura.voice import VoiceEngine, build_greeting, normalize_spoken_text

__all__ = [
    "AuraError",
    "ConfigError",
    "NetworkError",
    "SystemControlError",
    "VoiceEngine",
    "build_greeting",
    "normalize_spoken_text",
    "setup_logging",
]
