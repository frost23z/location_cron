import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.conf import settings

DATE_DIR_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
LISTING_DIR = settings.BASE_DIR / "rental_property_cron/app_data/dynamic/property_listing"
PROPERTY_FILE = "rental_property.csv"
REVIEW_FILE = "property_review.csv"
DETAILS_FILE = "property_details.json"


class ImportDirError(Exception):
    @classmethod
    def invalid_date(cls, date: str):
        return cls(f"Invalid date format: {date}. Expected YYYY-MM-DD.")

    @classmethod
    def not_found(cls, import_dir: Path):
        return cls(f"Import directory not found: {import_dir}")

    @classmethod
    def missing_files(cls, import_dir: Path):
        return cls(
            f"One or more required files are missing in {import_dir}. "
            f"Expected: {PROPERTY_FILE}, {REVIEW_FILE}, {DETAILS_FILE}"
        )


@dataclass
class RawPropertyData:
    property_rows: list[dict[str, str]]
    review_rows: list[dict[str, str]]
    details: dict[str, dict[str, Any]]  # property_id -> details mapping


def resolve_import_dir(date: str) -> Path:
    if not DATE_DIR_PATTERN.fullmatch(date):
        raise ImportDirError.invalid_date(date)
    import_dir = LISTING_DIR / date
    if not import_dir.is_dir():
        raise ImportDirError.not_found(import_dir)
    return import_dir


def load_files(import_dir: Path) -> RawPropertyData:
    property_file = import_dir / PROPERTY_FILE
    review_file = import_dir / REVIEW_FILE
    detail_file = import_dir / DETAILS_FILE

    if not (property_file.is_file() and review_file.is_file() and detail_file.is_file()):
        raise ImportDirError.missing_files(import_dir)

    with (
        property_file.open(newline="", encoding="utf-8") as properties,
        review_file.open(newline="", encoding="utf-8") as reviews,
        detail_file.open(encoding="utf-8") as details,
    ):
        property_rows = list(csv.DictReader(properties))
        review_rows = list(csv.DictReader(reviews))
        details_data = {item["property_id"]: item for item in json.load(details)}
        return RawPropertyData(property_rows, review_rows, details_data)
