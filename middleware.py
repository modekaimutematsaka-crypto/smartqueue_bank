from django.utils import timezone

from .models import Ticket

_last_cleanup_date = None


class DailyCleanupMiddleware:
    """Deletes 'delayed' tickets from previous days, at most once per day."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        global _last_cleanup_date
        today = timezone.now().date()
        if _last_cleanup_date != today:
            Ticket.objects.filter(status="delayed", created_at__date__lt=today).delete()
            _last_cleanup_date = today
        return self.get_response(request)
