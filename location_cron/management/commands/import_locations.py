import csv
from pathlib import Path

from django.conf import settings
from django.contrib.gis.geos import GEOSGeometry, Point
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from location_cron.models import Location


class Command(BaseCommand):
    help = "Import locations from a CSV file"

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv-file",
            type=str,
            help="Path to the CSV file to import",
            default=settings.BASE_DIR / "location_cron/app_data/dynamic/locations.csv",
        )

    def handle(self, *args, **options):
        csv_file = Path(options["csv_file"])

        if not csv_file.is_absolute():
            csv_file = settings.BASE_DIR / csv_file

        if not csv_file.is_file():
            raise CommandError(f"CSV file not found: {csv_file}")  # noqa: TRY003

        with csv_file.open(newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            locations = [
                Location(
                    location_id=int(row["location_id"]),
                    coordinates=Point(
                        float(row["longitude"]),
                        float(row["latitude"]),
                        srid=4326,
                    ),
                    country_code=row["country_code"],
                    city=row["city"],
                    state=row["state"],
                    location_name=row["location_name"],
                    bounding_polygon=(
                        GEOSGeometry(row["bounding_polygon"], srid=4326)
                        if row["bounding_polygon"]
                        else None
                    ),
                )
                for row in reader
            ]

        with transaction.atomic():
            Location.objects.bulk_create(
                locations,
                update_conflicts=True,
                update_fields=[
                    "coordinates",
                    "country_code",
                    "city",
                    "state",
                    "location_name",
                    "bounding_polygon",
                    "updated_at",
                ],
                unique_fields=["location_id"],
            )

        self.stdout.write(self.style.SUCCESS(f"Successfully imported {len(locations)} locations."))
