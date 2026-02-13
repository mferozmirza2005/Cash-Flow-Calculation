from django.core.validators import MinValueValidator, MaxValueValidator
from config.constants import ExecutionStatus
from django.utils import timezone
from django.db import models
from decimal import Decimal
from typing import Optional
import os


class ExecutionManager(models.Manager):
    """Custom manager for Execution model with advanced queries."""

    def successful(self):
        """Get all successful executions."""
        return self.filter(status=ExecutionStatus.SUCCESS.value)

    def failed(self):
        """Get all failed executions."""
        return self.filter(status=ExecutionStatus.FAILED.value)

    def recent(self, days: int = 30):
        """Get executions from the last N days."""
        cutoff_date = timezone.now() - timezone.timedelta(days=days)
        return self.filter(created_at__gte=cutoff_date)

    def with_statistics(self):
        """Get executions with calculated statistics."""
        return self.annotate(
            calculated_expansion_ratio=models.Case(
                models.When(
                    input_rows__gt=0,
                    then=models.F("output_rows") * 1.0 / models.F("input_rows"),
                ),
                default=Decimal("0.0"),
                output_field=models.DecimalField(max_digits=10, decimal_places=2),
            )
        )


class BaseModel(models.Model):
    """Abstract base model with common fields and behaviors."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Execution(BaseModel):
    """Enhanced execution model with advanced features."""

    class Status(models.TextChoices):
        PENDING = ExecutionStatus.PENDING.value, "Pending"
        PROCESSING = ExecutionStatus.PROCESSING.value, "Processing"
        SUCCESS = ExecutionStatus.SUCCESS.value, "Success"
        FAILED = ExecutionStatus.FAILED.value, "Failed"

    name = models.CharField(
        max_length=255, blank=True, help_text="Optional name for this execution"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    message = models.TextField(blank=True, help_text="Status message or error details")

    input_file = models.FileField(
        upload_to="inputs/%Y/%m/", help_text="Input CSV file containing employee data"
    )
    output_file = models.FileField(
        upload_to="outputs/%Y/%m/",
        blank=True,
        null=True,
        help_text="Generated output file with calculations",
    )

    input_rows = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(1000000)],
        help_text="Number of input rows processed",
    )
    output_rows = models.PositiveIntegerField(
        default=0,
        validators=[MaxValueValidator(10000000)],
        help_text="Number of output rows generated",
    )
    processing_time = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
        help_text="Processing time in seconds",
    )

    file_size_bytes = models.PositiveIntegerField(
        null=True, blank=True, help_text="Input file size in bytes"
    )
    checksum = models.CharField(
        max_length=64, blank=True, help_text="SHA256 checksum of input file"
    )

    objects = ExecutionManager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self) -> str:
        return f"Execution #{self.id} - {self.get_status_display()}"

    @property
    def expansion_ratio(self) -> float:
        """Calculate expansion ratio of output to input rows."""
        return self.output_rows / self.input_rows if self.input_rows > 0 else 0.0

    @property
    def is_complete(self) -> bool:
        """Check if execution has completed (success or failure)."""
        return self.status in [self.Status.SUCCESS, self.Status.FAILED]

    @property
    def is_successful(self) -> bool:
        """Check if execution completed successfully."""
        return self.status == self.Status.SUCCESS

    @property
    def input_filename(self) -> str:
        """Get the original filename of the input file."""
        return os.path.basename(self.input_file.name) if self.input_file else ""

    @property
    def output_filename(self) -> str:
        """Get the filename of the output file."""
        return os.path.basename(self.output_file.name) if self.output_file else ""

    @property
    def duration_display(self) -> str:
        """Human-readable processing duration."""
        if not self.processing_time:
            return "N/A"

        seconds = float(self.processing_time)
        if seconds < 60:
            return f"{seconds:.1f}s"
        elif seconds < 3600:
            return f"{seconds/60:.1f}m"
        else:
            return f"{seconds/3600:.1f}h"

    @property
    def progress_percentage(self) -> float:
        """Calculate progress percentage based on status."""
        if self.status == self.Status.PENDING:
            return 0.0
        elif self.status == self.Status.PROCESSING:
            return 50.0
        elif self.status in [self.Status.SUCCESS, self.Status.FAILED]:
            return 100.0
        return 0.0

    def mark_processing(self) -> None:
        """Mark execution as processing."""
        self.status = self.Status.PROCESSING
        self.save(update_fields=["status", "updated_at"])

    def mark_success(
        self, input_rows: int, output_rows: int, processing_time: Optional[float] = None
    ) -> None:
        """Mark execution as successful with statistics."""
        self.status = self.Status.SUCCESS
        self.input_rows = input_rows
        self.output_rows = output_rows
        if processing_time is not None:
            self.processing_time = Decimal(str(processing_time))
        self.message = "Processing completed successfully"
        self.save()

    def mark_failed(self, error_message: str) -> None:
        """Mark execution as failed with error message."""
        self.status = self.Status.FAILED
        self.message = error_message
        self.save()

    def calculate_checksum(self) -> str:
        """Calculate and store checksum of input file."""
        import hashlib

        if not self.input_file:
            return ""

        try:
            hasher = hashlib.sha256()
            with self.input_file.open("rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)

            self.checksum = hasher.hexdigest()
            self.save(update_fields=["checksum"])
            return self.checksum
        except Exception:
            return ""

    def clean(self):
        """Model validation."""
        super().clean()

        if self.input_rows < 0:
            raise models.ValidationError("Input rows cannot be negative")
        if self.output_rows < 0:
            raise models.ValidationError("Output rows cannot be negative")
        if self.processing_time and self.processing_time < 0:
            raise models.ValidationError("Processing time cannot be negative")
