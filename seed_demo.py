from django.core.management.base import BaseCommand

from queueing.models import Service

DEFAULT_SERVICES = [
    ("WD", "Withdrawal"),
    ("DP", "Deposit"),
    ("IQ", "Inquiries"),
    ("AO", "Account Opening"),
]


class Command(BaseCommand):
    help = "Create the default bank services so the check-in page has options."

    def handle(self, *args, **options):
        for code, name in DEFAULT_SERVICES:
            _, created = Service.objects.get_or_create(code=code, defaults={"name": name})
            self.stdout.write(f"{'Created' if created else 'Exists '}: {code} - {name}")
