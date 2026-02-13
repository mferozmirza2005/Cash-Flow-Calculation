"""
Cash flow calculation services implementing business logic.
"""
from typing import List, Tuple
from decimal import Decimal

from engine.domain.entities import Employee, CashFlowProjection
from engine.exceptions import CalculationError
from config.constants import ModelParameters


class MortalityCalculator:
    """Handles mortality probability calculations."""
    
    @staticmethod 
    def get_mortality_rates(age: int) -> Tuple[float, float]:
        """
        Get death and survival probabilities for given age.
        
        Args:
            age: Employee age
            
        Returns:
            Tuple of (death_probability, survival_probability)
        """
        if age in ModelParameters.MORTALITY_TABLE:
            return ModelParameters.MORTALITY_TABLE[age]
        
        # For ages not in table, use conservative estimates
        if age < min(ModelParameters.MORTALITY_TABLE.keys()):
            return (0.001, 0.999)  # Very low mortality for young ages
        elif age > max(ModelParameters.MORTALITY_TABLE.keys()):
            return (0.05, 0.95)   # Higher mortality for older ages
        else:
            # Interpolate between available values
            return MortalityCalculator._interpolate_mortality(age)
    
    @staticmethod
    def _interpolate_mortality(age: int) -> Tuple[float, float]:
        """Interpolate mortality rates for missing ages."""
        ages = sorted(ModelParameters.MORTALITY_TABLE.keys())
        
        # Find surrounding ages
        lower_age = max(a for a in ages if a < age)
        upper_age = min(a for a in ages if a > age)
        
        lower_rates = ModelParameters.MORTALITY_TABLE[lower_age]
        upper_rates = ModelParameters.MORTALITY_TABLE[upper_age]
        
        # Linear interpolation
        factor = (age - lower_age) / (upper_age - lower_age)
        
        death_prob = lower_rates[0] + factor * (upper_rates[0] - lower_rates[0])
        survival_prob = lower_rates[1] + factor * (upper_rates[1] - lower_rates[1])
        
        return (death_prob, survival_prob)


class SalaryProjector:
    """Handles salary projection calculations."""
    
    @staticmethod
    def calculate_future_salary(base_salary: Decimal, years: int) -> Decimal:
        """
        Calculate future salary with compound growth.
        
        Args:
            base_salary: Current base salary
            years: Number of years to project
            
        Returns:
            Projected future salary
        """
        if years <= 0:
            return base_salary
        
        growth_factor = Decimal(str(1 + ModelParameters.SALARY_INCREASE_RATE)) ** years
        return base_salary * growth_factor


class CashFlowCalculator:
    """Main cash flow calculation engine."""
    
    def __init__(self):
        self.mortality_calculator = MortalityCalculator()
        self.salary_projector = SalaryProjector()
    
    def calculate_employee_projections(self, employee: Employee) -> List[CashFlowProjection]:
        """
        Calculate cash flow projections for a single employee.
        
        Args:
            employee: Employee domain entity
            
        Returns:
            List of cash flow projections for each year until retirement
        """
        if not employee.is_eligible_for_calculation():
            return []
        
        projections = []
        
        try:
            for year in range(1, employee.years_to_retirement + 1):
                projection = self._calculate_yearly_projection(employee, year)
                projections.append(projection)
                
        except Exception as e:
            raise CalculationError(f"Failed to calculate projections for employee {employee.emp_id}: {str(e)}")
        
        return projections
    
    def _calculate_yearly_projection(self, employee: Employee, year: int) -> CashFlowProjection:
        """Calculate cash flow projection for a specific year."""
        projected_age = employee.current_age + year
        future_salary = self.salary_projector.calculate_future_salary(employee.salary, year)
        
        death_prob, survival_prob = self.mortality_calculator.get_mortality_rates(projected_age)
        
        # Expected death outflow = future_salary * survival_prob * death_prob
        expected_outflow = future_salary * Decimal(str(survival_prob)) * Decimal(str(death_prob))
        
        return CashFlowProjection(
            emp_id=employee.emp_id,
            emp_name=employee.emp_name,
            valuation_date=ModelParameters.VALUATION_DATE,
            date_birth=employee.date_birth,
            date_joining=employee.date_joining,
            current_age=employee.current_age,
            projection_year=year,
            projected_age=projected_age,
            base_salary=employee.salary,
            future_salary=future_salary,
            survival_probability=survival_prob,
            death_probability=death_prob,
            expected_death_outflow=expected_outflow
        )


class DiscountCalculator:
    """Handles present value and discount calculations."""
    
    @staticmethod
    def calculate_present_value(future_value: Decimal, years: int) -> Decimal:
        """
        Calculate present value using discount rate.
        
        Args:
            future_value: Future cash flow amount
            years: Number of years to discount
            
        Returns:
            Present value of future cash flow
        """
        if years <= 0:
            return future_value
        
        discount_factor = Decimal(str(1 + ModelParameters.DISCOUNT_RATE)) ** years
        return future_value / discount_factor
    
    @staticmethod
    def calculate_net_present_value(projections: List[CashFlowProjection]) -> Decimal:
        """Calculate total NPV of all projections."""
        total_npv = Decimal('0')
        
        for projection in projections:
            pv = DiscountCalculator.calculate_present_value(
                projection.expected_death_outflow, 
                projection.projection_year
            )
            total_npv += pv
        
        return total_npv