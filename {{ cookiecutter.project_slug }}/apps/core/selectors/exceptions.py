class SelectorError(ValueError):
    """Base exception for invalid dynamic selector configuration."""


class InvalidFilterError(SelectorError):
    """Raised when a filter, lookup, or relation path is invalid."""


class InvalidQueryOptionError(SelectorError):
    """Raised when a query optimization or slicing option is invalid."""
