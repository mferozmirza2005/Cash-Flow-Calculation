"""Views for execution management."""

from django.views.generic import ListView, DetailView
from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from django.db import models
from typing import Dict, Any
from pathlib import Path

from engine.services import ProcessingOrchestrator
from engine.models import Execution
from .base import BaseTemplateView


class ExecutionListView(ListView):
    """Advanced execution list view with filtering and pagination."""

    model = Execution
    template_name = "engine/history.html"
    context_object_name = "items"
    paginate_by = 20

    def get_queryset(self):
        """Get filtered and ordered queryset."""
        queryset = Execution.objects.with_statistics().select_related()

        status_filter = self.request.GET.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        search_term = self.request.GET.get("search")
        if search_term:
            queryset = queryset.filter(
                models.Q(name__icontains=search_term)
                | models.Q(id__icontains=search_term)
            )

        ordering = self.request.GET.get("ordering", "id")
        queryset = queryset.order_by(ordering)

        return queryset

    def get_context_data(self, **kwargs) -> Dict[str, Any]:
        """Add additional context for the template."""
        context = super().get_context_data(**kwargs)

        context.update(
            {
                "app_name": "Cash Flow Calculator",
                "current_user": (
                    self.request.user if hasattr(self.request, "user") else None
                ),
            }
        )

        context.update(
            {
                "total_executions": Execution.objects.count(),
                "successful_executions": Execution.objects.successful().count(),
                "failed_executions": Execution.objects.failed().count(),
                "recent_executions": Execution.objects.recent(7).count(),
                "total_input_rows": sum(e.input_rows for e in Execution.objects.all()),
                "status_filter": self.request.GET.get("status", ""),
                "search_term": self.request.GET.get("search", ""),
            }
        )

        return context


class ExecutionUploadView(BaseTemplateView):
    """Advanced upload view with real-time processing."""

    template_name = "engine/upload.html"

    def get_context_data(self, **kwargs) -> Dict[str, Any]:
        """Add recent executions to context."""
        context = super().get_context_data(**kwargs)
        context["latest"] = Execution.objects.order_by("-created_at")[:5]
        return context

    def get(self, request):
        """Display upload form."""
        return render(request, self.template_name, self.get_context_data())

    def post(self, request):
        """Handle file upload and processing."""
        try:
            csv_file = request.FILES.get("csv_file")
            if not csv_file:
                messages.error(request, "Please select a CSV file.")
                return render(request, self.template_name, self.get_context_data())

            execution = Execution.objects.create(
                input_file=csv_file,
                status=Execution.Status.PENDING,
                message="File uploaded, queued for processing",
            )

            execution.calculate_checksum()

            self._process_execution(execution)

            if execution.is_successful:
                messages.success(
                    request,
                    f"Processing completed successfully. "
                    f"{execution.input_rows} input rows → {execution.output_rows} output rows",
                )
            else:
                messages.error(request, f"Processing failed: {execution.message}")

            return redirect("engine:execution_history")

        except Exception as e:
            messages.error(request, f"Upload failed: {str(e)}")
            return render(request, self.template_name, self.get_context_data())

    def _process_execution(self, execution: Execution) -> None:
        """Process the execution with proper error handling."""
        orchestrator = ProcessingOrchestrator()

        try:
            execution.mark_processing()

            input_path = Path(execution.input_file.path)
            output_name = f"execution_{execution.id}_output.csv"
            output_path = Path(settings.MEDIA_ROOT) / "outputs" / output_name
            output_path.parent.mkdir(parents=True, exist_ok=True)

            result = orchestrator.execute_with_monitoring(input_path, output_path)

            if result.success:
                execution.output_file.name = str(Path("outputs") / output_name)
                execution.mark_success(
                    result.input_rows, result.output_rows, result.processing_time
                )
            else:
                execution.mark_failed(result.error_message)

        except Exception as e:
            execution.mark_failed(f"Processing error: {str(e)}")


class ExecutionDetailView(DetailView):
    """Detailed view of a single execution."""

    model = Execution
    template_name = "engine/execution_detail.html"
    context_object_name = "execution"

    def get_context_data(self, **kwargs) -> Dict[str, Any]:
        """Add additional execution details."""
        context = super().get_context_data(**kwargs)
        execution = self.get_object()

        context.update(
            {
                "app_name": "Cash Flow Calculator",
                "current_user": (
                    self.request.user if hasattr(self.request, "user") else None
                ),
            }
        )

        context.update(
            {
                "can_reprocess": execution.status
                in [Execution.Status.FAILED, Execution.Status.PENDING],
                "file_stats": self._get_file_statistics(execution),
            }
        )

        return context

    def _get_file_statistics(self, execution: Execution) -> Dict[str, Any]:
        """Get file statistics for display."""
        stats = {}

        if execution.input_file:
            try:
                stats["input_size"] = execution.input_file.size
                stats["input_name"] = execution.input_filename
            except:
                pass

        if execution.output_file:
            try:
                stats["output_size"] = execution.output_file.size
                stats["output_name"] = execution.output_filename
            except:
                pass

        return stats
