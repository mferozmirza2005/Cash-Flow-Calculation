from django.contrib import admin
from .models import Execution


@admin.register(Execution)
class ExecutionAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "status", "input_rows", "output_rows")
    readonly_fields = ("created_at",)
