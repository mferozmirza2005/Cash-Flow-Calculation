"""
Custom exceptions for the cash flow engine.
"""
from typing import List, Optional


class CashFlowEngineException(Exception):
    """Base exception class for cash flow engine."""
    pass


class ValidationError(CashFlowEngineException):
    """Raised when data validation fails."""
    
    def __init__(self, message: str, errors: Optional[List[str]] = None):
        self.message = message
        self.errors = errors or []
        super().__init__(self.message)


class FileProcessingError(CashFlowEngineException):
    """Raised when file processing fails."""
    pass


class CalculationError(CashFlowEngineException):
    """Raised when calculation logic fails."""
    pass