from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def health_check(request):
    """Return a minimal liveness response without exposing infrastructure details."""
    return JsonResponse({"status": "ok"})
