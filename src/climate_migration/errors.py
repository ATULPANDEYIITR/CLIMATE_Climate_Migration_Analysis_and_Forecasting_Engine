"""Domain exceptions exposed by the climate migration engine."""


class ClimateMigrationError(Exception):
    """Base exception for expected application errors."""


class DataValidationError(ClimateMigrationError):
    """Raised when the source dataset violates the data contract."""


class ModelTrainingError(ClimateMigrationError):
    """Raised when the observations cannot support model training."""


class ForecastError(ClimateMigrationError):
    """Raised when a future scenario cannot be forecast."""
