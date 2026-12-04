import re
from pathlib import Path

from django.conf import settings

DATE_DIR_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
LISTING_DIR = settings.BASE_DIR / "rental_property_cron/app_data/dynamic/property_listing"


class ImportDirError(Exception):
    @classmethod
    def invalid_date(cls, date: str):
        return cls(f"Invalid date format: {date}. Expected YYYY-MM-DD.")

    @classmethod
    def not_found(cls, import_dir: Path):
        return cls(f"Import directory not found: {import_dir}")


def resolve_import_dir(date: str) -> Path:
    if not DATE_DIR_PATTERN.fullmatch(date):
        raise ImportDirError.invalid_date(date)
    import_dir = LISTING_DIR / date
    if not import_dir.is_dir():
        raise ImportDirError.not_found(import_dir)
    return import_dir
