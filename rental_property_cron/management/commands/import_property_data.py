import re

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

DATE_DIR_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
LISTING_DIR = settings.BASE_DIR / "rental_property_cron/app_data/dynamic/property_listing"


class Command(BaseCommand):
    help = "Import rental properties, reviews and images from an extracted property_listing/<date>"

    def add_arguments(self, parser):
        parser.add_argument("date", type=str, help="Folder to import, as YYYY-MM-DD")

    def handle(self, *args, **options):
        date = options["date"]
        if not DATE_DIR_PATTERN.fullmatch(date):
            raise CommandError(f"Invalid date format: {date}. Expected YYYY-MM-DD.")
        import_dir = LISTING_DIR / date
        if not import_dir.is_dir():
            raise CommandError(f"Import directory not found: {import_dir}")

        self.stdout.write(self.style.SUCCESS(f"Importing data from {import_dir}"))
