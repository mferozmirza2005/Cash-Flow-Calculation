"""
File processing services and orchestration.
"""
from typing import List, Dict, Any
from pathlib import Path
import time

from engine.domain.entities import Employee, ProcessingResult, CashFlowProjection
from engine.services.validators import FileValidator, DataValidator
from engine.exceptions import FileProcessingError, ValidationError
from engine.services.calculators import CashFlowCalculator
from engine.services.exporters import CSVExporter


class EmployeeDataProcessor:
    """Processes employee data from CSV files."""
    
    def __init__(self):
        self.file_validator = FileValidator()
        self.data_validator = DataValidator()
        self.calculator = CashFlowCalculator()
    
    def process_csv_file(self, input_path: Path, output_path: Path) -> ProcessingResult:
        """
        Main processing pipeline for CSV files.
        
        Args:
            input_path: Path to input CSV file
            output_path: Path for output CSV file
            
        Returns:
            ProcessingResult with processing statistics and results
        """
        start_time = time.time()
        
        try:
            # Validate file
            self._validate_input_file(input_path)
            
            # Parse and validate data
            raw_data = self.file_validator.validate_csv_structure(input_path)
            
            # Convert to domain entities
            employees = self._convert_to_employees(raw_data)
            
            # Process calculations
            all_projections = self._process_calculations(employees)
            
            # Export results
            self._export_results(all_projections, output_path)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                input_rows=len(employees),
                output_rows=len(all_projections),
                projections=all_projections,
                processing_time=processing_time,
                success=True
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            return ProcessingResult(
                input_rows=0,
                output_rows=0,
                projections=[],
                processing_time=processing_time,
                success=False,
                error_message=str(e)
            )
    
    def _validate_input_file(self, file_path: Path) -> None:
        """Validate input file meets requirements."""
        if not file_path.exists():
            raise FileProcessingError(f"File does not exist: {file_path}")
        
        self.file_validator.validate_file_extension(file_path)
        self.file_validator.validate_file_size(file_path)
    
    def _convert_to_employees(self, raw_data: List[Dict[str, Any]]) -> List[Employee]:
        """Convert validated raw data to Employee domain entities."""
        employees = []
        
        for data in raw_data:
            try:
                employee = Employee(
                    emp_id=data['emp_id'],
                    emp_name=data['emp_name'],
                    date_birth=data['date_birth'],
                    date_joining=data['date_joining'],
                    salary=data['salary']
                )
                employees.append(employee)
            except Exception as e:
                raise ValidationError(f"Error creating employee {data.get('emp_id', 'Unknown')}: {str(e)}")
        
        return employees
    
    def _process_calculations(self, employees: List[Employee]) -> List[CashFlowProjection]:
        """Process cash flow calculations for all employees."""
        all_projections = []
        
        for employee in employees:
            if employee.is_eligible_for_calculation():
                projections = self.calculator.calculate_employee_projections(employee)
                all_projections.extend(projections)
        
        return all_projections
    
    def _export_results(self, projections: List[CashFlowProjection], output_path: Path) -> None:
        """Export results to CSV file."""
        exporter = CSVExporter()
        exporter.export_projections(projections, output_path)


class BatchProcessor:
    """Handles batch processing of multiple files."""
    
    def __init__(self):
        self.processor = EmployeeDataProcessor()
    
    def process_multiple_files(self, file_pairs: List[tuple]) -> List[ProcessingResult]:
        """
        Process multiple input/output file pairs.
        
        Args:
            file_pairs: List of (input_path, output_path) tuples
            
        Returns:
            List of ProcessingResult objects
        """
        results = []
        
        for input_path, output_path in file_pairs:
            result = self.processor.process_csv_file(Path(input_path), Path(output_path))
            results.append(result)
        
        return results


class ProcessingOrchestrator:
    """Orchestrates the entire processing pipeline with advanced features."""
    
    def __init__(self):
        self.processor = EmployeeDataProcessor()
    
    def execute_with_monitoring(self, input_path: Path, output_path: Path, 
                              progress_callback=None) -> ProcessingResult:
        """
        Execute processing with progress monitoring.
        
        Args:
            input_path: Input CSV file path
            output_path: Output CSV file path  
            progress_callback: Optional callback for progress updates
            
        Returns:
            ProcessingResult with execution details
        """
        if progress_callback:
            progress_callback("Starting file validation...", 10)
        
        try:
            result = self.processor.process_csv_file(input_path, output_path)
            
            if progress_callback:
                if result.success:
                    progress_callback("Processing completed successfully", 100)
                else:
                    progress_callback(f"Processing failed: {result.error_message}", 100)
            
            return result
            
        except Exception as e:
            if progress_callback:
                progress_callback(f"Unexpected error: {str(e)}", 100)
            raise