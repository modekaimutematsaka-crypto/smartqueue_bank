import logging
import os

from django.db.models import Count
from django.utils import timezone

from .phone import format_phone

logger = logging.getLogger(__name__)

# --- SMS CONFIGURATION ---
# Credentials come from environment variables. Without an API key the system
# runs in "simulation" mode: messages are logged on the ticket, not sent.
AT_USERNAME = os.environ.get("AT_USERNAME", "sandbox")
AT_API_KEY = os.environ.get("AT_API_KEY", "")

sms = None
if AT_API_KEY:
    try:
        import africastalking

        africastalking.initialize(AT_USERNAME, AT_API_KEY)
        sms = africastalking.SMS
    except Exception as exc:  # missing package or bad credentials
        logger.warning("SMS gateway failed to initialize: %s", exc)
        sms = None


def normalize_phone(raw_phone, country_code="+263"):
    """Kept for backwards compatibility; see phone.format_phone."""
    return format_phone(raw_phone, country_code)


def send_sms_notification(ticket, message):
    """Log the message on the ticket and send it by SMS when configured.

    Returns True if the SMS was sent (or simulated because no gateway is
    configured), False if there was no usable number or sending failed.
    """
    ticket.sms_log = message
    ticket.save(update_fields=["sms_log", "updated_at"])

    phone = ticket.phone_number or format_phone(ticket.raw_phone, ticket.country_code)
    if not phone:
        logger.warning("SMS not sent for ticket %s: no phone number", ticket.ticket_number)
        return False

    if sms is None:
        logger.info("SIMULATED SMS to %s: %s", phone, message)
        return True

    try:
        response = sms.send(message, [phone], sender_id=None)
        logger.info("SMS sent for ticket %s: %s", ticket.ticket_number, response)
        return True
    except Exception as exc:
        logger.error("SMS failed for ticket %s: %s", ticket.ticket_number, exc)
        return False


def get_queue_analytics():
    from .models import Ticket

    today = timezone.now().date()
    completed = Ticket.objects.filter(status="done", completed_at__date=today)

    # --- AVG SERVICE TIME ---
    durations = []
    for t in completed:
        if t.called_at and t.completed_at:
            durations.append(max(0, (t.completed_at - t.called_at).total_seconds() / 60))
    avg_service_time = sum(durations) / len(durations) if durations else 0

    # --- AVG WAIT TIME ---
    now = timezone.now()
    waiting = Ticket.objects.filter(status="waiting")
    wait_times = [max(0, (now - t.created_at).total_seconds() / 60) for t in waiting]
    avg_wait = sum(wait_times) / len(wait_times) if wait_times else 0

    # --- SERVICE DOMINANCE (for manager charts) ---
    service_stats = (
        Ticket.objects.filter(created_at__date=today)
        .values("service__name")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    return {
        "completed_today": completed.count(),
        "avg_service_time": round(avg_service_time, 1),
        "avg_wait_time": round(avg_wait, 1),
        "total_in_system": Ticket.objects.filter(status__in=["waiting", "serving", "delayed"]).count(),
        "service_stats": list(service_stats),
    }
