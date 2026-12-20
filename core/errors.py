"""Exceptions that carry user-friendly messages (the GUI shows them instead of crashing)."""


class DataLoadError(Exception):
    """The file could not be read or is unsuitable."""


class PlotError(Exception):
    """A chart cannot be drawn for the current selection."""


class ValidationError(Exception):
    """The chosen setup is invalid. `errors` is a list of plain-language problems."""

    def __init__(self, errors, warnings=None):
        self.errors = [errors] if isinstance(errors, str) else list(errors)
        self.warnings = list(warnings or [])
        super().__init__("\n".join(self.errors))
