"""Views package for the cash flow engine."""

from engine.views_legacy import home, execution_history, download_csv, download_output, download_input
from .execution_views import ExecutionListView, ExecutionUploadView, ExecutionDetailView
from .base import BaseView, BaseTemplateView

__all__ = [
    # Legacy views
    "home",
    "execution_history", 
    "download_csv",
    "download_output",
    "download_input",
    # New class-based views
    "ExecutionListView",
    "ExecutionUploadView",
    "ExecutionDetailView", 
    "BaseView",
    "BaseTemplateView",
]
