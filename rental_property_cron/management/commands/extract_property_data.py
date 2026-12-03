import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

ALLOWED_SUFFIXES = {".csv", ".json"}
DATE_FORMAT = "%Y%m%d"


class Command(BaseCommand):
    help = "Extract property data from a ZIP file"

    def add_arguments(self, parser):
        parser.add_argument("filepath", type=str, help="Path to the ZIP file to extract")

    def handle(self, *args, **options):
        filepath = Path(options["filepath"])

        if not filepath.is_absolute():
            filepath = settings.BASE_DIR / filepath
        if not filepath.is_file():
            raise CommandError(f"ZIP file not found: {filepath}")  # noqa: TRY003

        date = _validate_date_format(filepath)

        destination_dir = (
            settings.BASE_DIR / "rental_property_cron/app_data/dynamic/property_listing" / date
        )

        destination_dir.mkdir(parents=True, exist_ok=True)

        extracted: set[str] = set()
        try:
            with zipfile.ZipFile(filepath) as zip_ref:
                for member in zip_ref.infolist():
                    member_path = Path(member.filename)
                    if (
                        member.is_dir()
                        or member_path.suffix.lower() not in ALLOWED_SUFFIXES
                        or "__MACOSX" in member_path.parts
                        or member_path.name.startswith("._")
                    ):
                        continue

                    member.filename = member_path.name  # drop nested folders
                    if member.filename in extracted:
                        raise CommandError(f"Duplicate file name in ZIP: {member.filename}")  # noqa: TRY003
                    extracted.add(member.filename)

                    zip_ref.extract(member, destination_dir)
        except zipfile.BadZipFile as exc:
            raise CommandError(f"Invalid ZIP file: {filepath}") from exc  # noqa: TRY003

        self.stdout.write(
            self.style.SUCCESS(f"Extracted {len(extracted)} files to {destination_dir}")
        )


def _validate_date_format(filepath: Path) -> str:
    date_str = filepath.stem.split("_")[-1]
    if len(date_str) != 8 or not date_str.isdigit():
        raise CommandError(f"Invalid date in file name '{date_str}': expected *_YYYYMMDD.zip")  # noqa: TRY003
    try:
        return str(
            datetime.strptime(date_str, DATE_FORMAT).date()  # noqa: DTZ007
        )  # valid date in YYYY-MM-DD format

    except ValueError as exc:
        raise CommandError(f"Invalid date in file name '{filepath.name}': not a real date") from exc  # noqa: TRY003
