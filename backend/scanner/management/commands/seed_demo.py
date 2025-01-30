from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from scanner.models import Scan

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed database with demo scan data'

    def handle(self, *args, **options):
        if Scan.objects.exists():
            self.stdout.write(self.style.WARNING('Data already exists, skipping seed'))
            return

        # TODO: wire up seeding steps
        self.stdout.write(self.style.SUCCESS('Done'))
