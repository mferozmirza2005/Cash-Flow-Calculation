"""
Validation services for data integrity and business rules.
"""
from decimal import Decimal, InvalidOperation
from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path
import csv

from dateutil.parser import parse as dt_parse

from engine.exceptions import ValidationError, FileProcessingError
from config.constants import FileValidationRules, BusinessRules
from config.constants import ModelParameters
from engine.domain.entities import Employee


class FileValidator:
    """Validates uploaded files against business rules."""
    
    @staticmethod
    def validate_file_extension(file_path: Path) -> None:
        """Validate file has allowed extension."""
        if file_path.suffix.lower() not in FileValidationRules.ALLOWED_EXTENSIONS:
            raise ValidationError(
                f"Invalid file extension. Allowed: {', '.join(FileValidationRules.ALLOWED_EXTENSIONS)}"
            )
    
    @staticmethod 
    def validate_file_size(file_path: Path) -> None:
        """Validate file size within limits."""
        file_size = file_path.stat().st_size
        if file_size > FileValidationRules.MAX_FILE_SIZE:
            max_mb = FileValidationRules.MAX_FILE_SIZE / (1024 * 1024)
            raise ValidationError(f"File size exceeds maximum limit of {max_mb}MB")
    
    @staticmethod
    def validate_csv_structure(file_path: Path) -> List[Dict[str, Any]]:
        """Validate CSV structure and return parsed data."""
        try:
            with file_path.open("r", newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                
                # Validate headers
                missing_columns = set(FileValidationRules.REQUIRED_COLUMNS) - set(reader.fieldnames or [])
                if missing_columns:
                    raise ValidationError(
                        f"Missing required columns: {', '.join(missing_columns)}"
                    )
                
                # Parse and validate data
                rows = []
                for row_num, row in enumerate(reader, start=2):
                    try:
                        validated_row = DataValidator.validate_employee_row(row, row_num)
                        rows.append(validated_row)
                    except ValidationError as e:
                        raise ValidationError(f"Row {row_num}: {e.message}")
                
                if not rows:
                    raise ValidationError("CSV file contains no data rows")
                
                return rows
                
        except UnicodeDecodeError:
            raise FileProcessingError("Unable to decode file. Please ensure it's a valid CSV with UTF-8 encoding")
        except csv.Error as e:
            raise FileProcessingError(f"CSV parsing error: {str(e)}")


class DataValidator:
    """Validates individual data records."""
    
    @staticmethod
    def validate_employee_row(row: Dict[str, str], row_number: int) -> Dict[str, Any]:
        """Validate and convert a single employee row."""
        errors = []
        validated_data = {}
        
        # Validate emp_id
        emp_id = row.get('emp_id', '').strip()
        if not emp_id:
            errors.append("emp_id is required")
        validated_data['emp_id'] = emp_id
        
        # Validate emp_name
        emp_name = row.get('emp_name', '').strip()
        if not emp_name:
            errors.append("emp_name is required")
        validated_data['emp_name'] = emp_name
        
        # Validate date_birth
        try:
            date_birth = DataValidator._parse_date(row.get('date_birth', ''))
            age = DataValidator._calculate_age(date_birth)
            if age < BusinessRules.MIN_AGE or age > BusinessRules.MAX_AGE:
                errors.append(f"Age must be between {BusinessRules.MIN_AGE} and {BusinessRules.MAX_AGE}")
            validated_data['date_birth'] = date_birth
        except (ValueError, TypeError):
            errors.append("date_birth must be a valid date")
        
        # Validate date_joining
        try:
            date_joining = DataValidator._parse_date(row.get('date_joining', ''))
            validated_data['date_joining'] = date_joining
        except (ValueError, TypeError):
            errors.append("date_joining must be a valid date")
        
        # Validate salary
        try:
            salary = DataValidator._parse_decimal(row.get('salary', '0'))
            if salary < BusinessRules.MIN_SALARY or salary > BusinessRules.MAX_SALARY:
                errors.append(f"Salary must be between {BusinessRules.MIN_SALARY:,} and {BusinessRules.MAX_SALARY:,}")
            validated_data['salary'] = salary
        except (ValueError, InvalidOperation):
            errors.append("salary must be a valid number")
        
        if errors:
            raise ValidationError(f"Validation errors: {'; '.join(errors)}")
        
        return validated_data
    
    @staticmethod
    def _parse_date(date_str: str) -> datetime.date:
        """Parse date string to date object."""
        if not date_str or date_str.strip() == '':
            raise ValueError("Date string is empty")
        
        parsed_date = dt_parse(date_str.strip())
        return parsed_date.date() if hasattr(parsed_date, 'date') else parsed_date
    
    @staticmethod
    def _parse_decimal(value_str: str) -> Decimal:
        """Parse string to Decimal, handling common formatting."""
        if not value_str or value_str.strip() == '':
            return Decimal('0')
        
        # Remove common formatting
        clean_value = value_str.strip().replace(',', '').replace('$', '')
        return Decimal(clean_value)
    
    @staticmethod
    def _calculate_age(birth_date: datetime.date) -> int:
        """Calculate age from birth date."""
        from config.constants import ModelParameters
        import math
        
        days = (ModelParameters.VALUATION_DATE - birth_date).days + 1
        return int(math.floor(days / 365.25))


class BusinessRuleValidator:
    """Validates business logic rules."""
    
    @staticmethod
    def validate_employee_for_processing(employee: Employee) -> None:
        """Validate employee meets business rules for processing."""
        if not employee.is_eligible_for_calculation():
            raise ValidationError(
                f"Employee {employee.emp_id} is not eligible for calculation "
                f"(age: {employee.current_age}, retirement age: {ModelParameters.RETIREMENT_AGE})"
            )