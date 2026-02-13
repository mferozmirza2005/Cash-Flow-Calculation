from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from django.http import FileResponse, Http404
from django.conf import settings
from pathlib import Path

from .services import process_cashflow_csv
from .models import Execution

@require_http_methods(["GET", "POST"])
def home(request):
    if request.method == "GET":
        latest = Execution.objects.order_by("-created_at")[:20]
        return render(request, "engine/upload.html", {"latest": latest})
    else:
        f = request.FILES.get("csv_file")
        if not f:
            return render(request, "engine/upload.html", {"error": "Please choose a CSV file."})

        ex = Execution.objects.create(input_file=f, status="PENDING", message="Queued")

        try:
            input_path = Path(ex.input_file.path)
            out_name = f"execution_{ex.id}_output.csv"
            out_path = Path(settings.MEDIA_ROOT) / "outputs" / out_name
            out_path.parent.mkdir(parents=True, exist_ok=True)

            input_rows, output_rows = process_cashflow_csv(
                input_csv_path=input_path,
                output_csv_path=out_path,
            )

            ex.output_file.name = str(Path("outputs") / out_name)
            ex.input_rows = input_rows
            ex.output_rows = output_rows
            ex.status = "SUCCESS"
            ex.message = "Processed successfully"
            ex.save()

        except Exception as e:
            ex.status = "FAILED"
            ex.message = f"{type(e).__name__}: {e}"
            ex.save()

        return redirect("engine:execution_history")


def execution_history(request):
    items = Execution.objects.order_by("-created_at")
    return render(request, "engine/history.html", {"items": items})


def download_input(request, pk: int):
    ex = get_object_or_404(Execution, pk=pk)
    if not ex.input_file:
        raise Http404("No input file")
    return FileResponse(open(ex.input_file.path, "rb"), as_attachment=True, filename=Path(ex.input_file.name).name)


def download_output(request, pk: int):
    ex = get_object_or_404(Execution, pk=pk)
    if not ex.output_file:
        raise Http404("No output file")
    return FileResponse(open(ex.output_file.path, "rb"), as_attachment=True, filename=Path(ex.output_file.name).name)

def download_csv(request, pk):
    """Download CSV output by execution pk."""
    ex = get_object_or_404(Execution, pk=pk)
    if not ex.output_file:
        raise Http404("No output file")
    return FileResponse(
        open(ex.output_file.path, "rb"), 
        as_attachment=True, 
        filename=f"execution_{pk}_output.csv"
    )
