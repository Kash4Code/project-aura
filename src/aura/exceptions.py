
"""Domain exceptions for Project AURA."""





class AuraError(Exception):

    """Base exception for all Project AURA errors."""





class ConfigError(AuraError):

    """Raised when configuration or environment setup is invalid."""





class SystemControlError(AuraError):

    """Raised when an OS-level action fails or is rejected."""





class NetworkError(AuraError):

    """Raised when an external API or network request fails."""

