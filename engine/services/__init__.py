from .calculators import CashFlowCalculator, MortalityCalculator, SalaryProjector
from .exporters import CSVExporter, JSONExporter, ExcelExporter, ExporterFactory
from .processors import EmployeeDataProcessor, ProcessingOrchestrator
from .validators import FileValidator, DataValidator

# Compatibility function for legacy views
def process_cashflow_csv(input_csv_path, output_csv_path):
    """Legacy compatibility function for processing CSV files."""
    orchestrator = ProcessingOrchestrator()
    result = orchestrator.execute_with_monitoring(input_csv_path, output_csv_path)
    
    if result.success:
        return result.input_rows, result.output_rows
    else:
        raise Exception(result.error_message)

__all__ = [
    'EmployeeDataProcessor',
    'ProcessingOrchestrator', 
    'CashFlowCalculator',
    'MortalityCalculator',
    'SalaryProjector',
    'FileValidator',
    'DataValidator',
    'CSVExporter',
    'JSONExporter', 
    'ExcelExporter',
    'ExporterFactory',
    'process_cashflow_csv',
]