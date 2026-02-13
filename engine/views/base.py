# engine/views/base.py
"""
Base view classes with common functionality.
"""
from django.http import JsonResponse
from django.views.generic import View, TemplateView
from django.contrib import messages
from typing import Dict, Any

from engine.exceptions import CashFlowEngineException


class BaseView(View):
    """Base view with common functionality."""
    
    def dispatch(self, request, *args, **kwargs):
        """Override dispatch to handle common error cases."""
        try:
            return super().dispatch(request, *args, **kwargs)
        except CashFlowEngineException as e:
            messages.error(request, str(e))
            return self.handle_engine_error(e)
        except Exception as e:
            messages.error(request, f"An unexpected error occurred: {str(e)}")
            return self.handle_unexpected_error(e)
    
    def handle_engine_error(self, error: CashFlowEngineException):
        """Handle engine-specific errors."""
        # Default implementation - subclasses can override
        return JsonResponse({'error': str(error)}, status=400)
    
    def handle_unexpected_error(self, error: Exception):
        """Handle unexpected errors."""
        # Default implementation - subclasses can override  
        return JsonResponse({'error': 'Internal server error'}, status=500)


class BaseTemplateView(TemplateView):
    """Base template view with common context."""
    
    def get_context_data(self, **kwargs) -> Dict[str, Any]:
        """Add common context variables."""
        context = super().get_context_data(**kwargs)
        context.update(self.get_base_context())
        return context
    
    def get_base_context(self) -> Dict[str, Any]:
        """Get base context data for all views."""
        return {
            'app_name': 'Cash Flow Calculator',
            'current_user': self.request.user if hasattr(self.request, 'user') else None,
        }