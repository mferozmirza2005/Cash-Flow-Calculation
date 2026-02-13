"""
Data export services for various output formats.
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List
import csv

from engine.domain.entities import CashFlowProjection, ProcessingResult
from engine.exceptions import FileProcessingError


class BaseExporter(ABC):
    """Abstract base class for data exporters."""
    
    @abstractmethod
    def export_projections(self, projections: List[CashFlowProjection], output_path: Path) -> None:
        """Export cash flow projections to specified format."""
        pass


class CSVExporter(BaseExporter):
    """CSV format exporter implementation."""
    
    OUTPUT_FIELDS = [
        "emp_id",
        "emp_name", 
        "valuation_date",
        "date_birth",
        "date_joining",
        "current_age",
        "projection_year",
        "age",
        "base_salary",
        "future_salary",
        "survival_px",
        "death_qx",
        "expected_death_outflow",
    ]
    
    def export_projections(self, projections: List[CashFlowProjection], output_path: Path) -> None:
        """Export projections to CSV file."""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with output_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.OUTPUT_FIELDS)
                writer.writeheader()
                
                for projection in projections:
                    writer.writerow(projection.to_dict())
                    
        except Exception as e:
            raise FileProcessingError(f"Failed to export CSV: {str(e)}")
    
    def export_summary_report(self, result: ProcessingResult, output_path: Path) -> None:
        """Export processing summary report."""
        try:
            summary_data = {
                "input_rows": result.input_rows,
                "output_rows": result.output_rows,
                "expansion_ratio": f"{result.expansion_ratio:.2f}",
                "processing_time_seconds": f"{result.processing_time:.2f}",
                "success": result.success,
                "error_message": result.error_message or ""
            }
            
            with output_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=summary_data.keys())
                writer.writeheader()
                writer.writerow(summary_data)
                
        except Exception as e:
            raise FileProcessingError(f"Failed to export summary: {str(e)}")


class JSONExporter(BaseExporter):
    """JSON format exporter implementation."""
    
    def export_projections(self, projections: List[CashFlowProjection], output_path: Path) -> None:
        """Export projections to JSON file."""
        import json
        from decimal import Decimal
        
        def decimal_serializer(obj):
            if isinstance(obj, Decimal):
                return float(obj)
            raise TypeError
        
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            data = [projection.to_dict() for projection in projections]
            
            with output_path.open("w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=decimal_serializer)
                
        except Exception as e:
            raise FileProcessingError(f"Failed to export JSON: {str(e)}")


class ExcelExporter(BaseExporter):
    """Excel format exporter implementation."""
    
    def export_projections(self, projections: List[CashFlowProjection], output_path: Path) -> None:
        """Export projections to Excel file."""
        try:
            import openpyxl
            from openpyxl.utils import get_column_letter
            from openpyxl.styles import Font, PatternFill
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            workbook = openpyxl.Workbook()
            worksheet = workbook.active
            worksheet.title = "Cash Flow Projections"
            
            headers = CSVExporter.OUTPUT_FIELDS
            for col, header in enumerate(headers, 1):
                cell = worksheet.cell(row=1, column=col, value=header.replace('_', ' ').title())
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            
            for row, projection in enumerate(projections, 2):
                data = projection.to_dict()
                for col, field in enumerate(headers, 1):
                    worksheet.cell(row=row, column=col, value=data[field])
            
            for column in worksheet.columns:
                max_length = 0
                column_letter = get_column_letter(column[0].column)
                
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
            
            workbook.save(output_path)
            
        except ImportError:
            raise FileProcessingError("openpyxl package required for Excel export")
        except Exception as e:
            raise FileProcessingError(f"Failed to export Excel: {str(e)}")


class ExporterFactory:
    """Factory for creating appropriate exporters based on file format."""
    
    _exporters = {
        '.csv': CSVExporter,
        '.json': JSONExporter,
        '.xlsx': ExcelExporter,
    }
    
    @classmethod
    def create_exporter(cls, file_path: Path) -> BaseExporter:
        """Create appropriate exporter based on file extension."""
        extension = file_path.suffix.lower()
        
        if extension not in cls._exporters:
            raise ValueError(f"Unsupported export format: {extension}")
        
        return cls._exporters[extension]()