"""
Application-wide constants and configuration settings.
"""
from typing import Dict, Tuple
from datetime import date
from enum import Enum


class ExecutionStatus(Enum):
    """Enumeration for execution status values."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS" 
    FAILED = "FAILED"


class ModelParameters:
    """Centralized model parameters for cash flow calculations."""
    
    VALUATION_DATE: date = date(2024, 1, 1)
    DISCOUNT_RATE: float = 0.05
    SALARY_INCREASE_RATE: float = 0.05
    RETIREMENT_AGE: int = 60
    
    # Mortality table with death probability (qx) and survival probability (px)
    MORTALITY_TABLE: Dict[int, Tuple[float, float]] = {
        35: (0.00229, 0.99771),
        36: (0.00229, 0.99771), 
        37: (0.00229, 0.99771),
        38: (0.00229, 0.99771),
        39: (0.00229, 0.99771),
        40: (0.00321, 0.99679),
        41: (0.00321, 0.99679),
        42: (0.00321, 0.99679),
        43: (0.00321, 0.99679),
        44: (0.00321, 0.99679),
        45: (0.00463, 0.99537),
        46: (0.00475, 0.99525),
        47: (0.00475, 0.99525),
        48: (0.00475, 0.99525),
        49: (0.00475, 0.99525),
        50: (0.00706, 0.99294),
        51: (0.00706, 0.99294),
        52: (0.00706, 0.99294),
        53: (0.00706, 0.99294),
        54: (0.00706, 0.99294),
        55: (0.01029, 0.98971),
        56: (0.01029, 0.98971),
        57: (0.01029, 0.98971),
        58: (0.01029, 0.98971),
        59: (0.01029, 0.98971),
    }


class FileValidationRules:
    """File validation rules and constraints."""
    
    ALLOWED_EXTENSIONS = ['.csv']
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    
    REQUIRED_COLUMNS = [
        'emp_id',
        'emp_name', 
        'date_birth',
        'date_joining',
        'salary'
    ]


class BusinessRules:
    """Business logic validation rules."""
    
    MIN_AGE = 18
    MAX_AGE = 65
    MIN_SALARY = 0
    MAX_SALARY = 10_000_000