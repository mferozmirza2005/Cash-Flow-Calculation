"""
Domain entities representing core business objects.
"""
from dataclasses import dataclass
from typing import List, Optional
from decimal import Decimal
from datetime import date
import math

from config.constants import ModelParameters


@dataclass
class Employee:
    """Employee domain entity."""
    
    emp_id: str
    emp_name: str
    date_birth: date
    date_joining: date
    salary: Decimal
    
    def __post_init__(self):
        """Validate employee data after initialization."""
        if not self.emp_id:
            raise ValueError("Employee ID is required")
        if not self.emp_name:
            raise ValueError("Employee name is required")
        if self.salary < 0:
            raise ValueError("Salary cannot be negative")
    
    @property
    def current_age(self) -> int:
        """Calculate current age using Excel-compatible formula."""
        days = (ModelParameters.VALUATION_DATE - self.date_birth).days + 1
        return int(math.floor(days / 365.25))
    
    @property
    def years_to_retirement(self) -> int:
        """Calculate years remaining until retirement."""
        return max(0, ModelParameters.RETIREMENT_AGE - self.current_age)
    
    def is_eligible_for_calculation(self) -> bool:
        """Check if employee is eligible for cash flow calculations."""
        return (
            self.current_age < ModelParameters.RETIREMENT_AGE and
            self.years_to_retirement > 0
        )


@dataclass
class CashFlowProjection:
    """Cash flow projection for a specific year."""
    
    emp_id: str
    emp_name: str
    valuation_date: date
    date_birth: date
    date_joining: date
    current_age: int
    projection_year: int
    projected_age: int
    base_salary: Decimal
    future_salary: Decimal
    survival_probability: float
    death_probability: float
    expected_death_outflow: Decimal
    
    def to_dict(self) -> dict:
        """Convert projection to dictionary for CSV output."""
        return {
            "emp_id": self.emp_id,
            "emp_name": self.emp_name,
            "valuation_date": self.valuation_date.isoformat(),
            "date_birth": self.date_birth.isoformat(),
            "date_joining": self.date_joining.isoformat(),
            "current_age": self.current_age,
            "projection_year": self.projection_year,
            "age": self.projected_age,
            "base_salary": f"{self.base_salary:,.0f}",
            "future_salary": f"{self.future_salary:,.0f}",
            "survival_px": f"{self.survival_probability * 100:.3f}%",
            "death_qx": f"{self.death_probability * 100:.3f}%",
            "expected_death_outflow": f"{self.expected_death_outflow:,.2f}",
        }


@dataclass
class ProcessingResult:
    """Result of cash flow processing operation."""
    
    input_rows: int
    output_rows: int
    projections: List[CashFlowProjection]
    processing_time: float
    success: bool
    error_message: Optional[str] = None
    
    @property
    def expansion_ratio(self) -> float:
        """Calculate the expansion ratio of output to input rows."""
        return self.output_rows / self.input_rows if self.input_rows > 0 else 0.0