"""Custom exceptions - turned into clean JSON responses with meaningful status codes in main.py."""


class ModelNotReadyError(Exception):
    """The model artifacts have not been loaded (model not trained yet)."""


class BeatFormatError(Exception):
    """The uploaded / posted heartbeat data has the wrong shape or contains invalid numbers."""
