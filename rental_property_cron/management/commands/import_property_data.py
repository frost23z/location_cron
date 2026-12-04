import csv
import json
import logging
import re
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from location_cron.models import Location
from rental_property_cron.models import PropertyImage, RentalProperty, Review

logger = logging.getLogger("import_property_data")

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

        property_file = import_dir / "rental_property.csv"
        property_review_file = import_dir / "property_review.csv"
        property_detail_file = import_dir / "property_details.json"

        if (
            not property_file.is_file()
            or not property_review_file.is_file()
            or not property_detail_file.is_file()
        ):
            raise CommandError(
                f"One or more required files are missing in {import_dir}. "
                "Expected: rental_property.csv, property_review.csv, property_details.json"
            )

        with (
            property_file.open(newline="", encoding="utf-8") as properties,
            property_review_file.open(newline="", encoding="utf-8") as property_reviews,
            property_detail_file.open(encoding="utf-8") as property_details,
        ):
            property_reader = csv.DictReader(properties)
            review_reader = csv.DictReader(property_reviews)
            details_json = json.load(property_details)
            details_data = {item["property_id"]: item for item in details_json}

            review_list = []
            scores: defaultdict[str, list[Decimal]] = defaultdict(list)
            for review_row in review_reader:
                score = Decimal(review_row["review_score"])
                scores[review_row["property_id"]].append(score)
                review_list.append(
                    Review(
                        review_id=review_row["review_id"],
                        property_id=review_row["property_id"],
                        reviewer_name=review_row["reviewer_name"],
                        short_description=review_row["short_description"],
                        review_score=score,
                        checkin_date=review_row["checkin_date"],
                        checkout_date=review_row["checkout_date"],
                        review_date=review_row["review_date"],
                    )
                )

            property_images = []

            properties_list = []
            for row in property_reader:
                images = details_data.get(row["property_id"], {}).get("images", [])
                property_images.extend(
                    PropertyImage(property_id=row["property_id"], url=image_url)
                    for image_url in images
                )
                point = Point(
                    float(row["longitude"]),
                    float(row["latitude"]),
                    srid=4326,
                )
                location_data = (
                    Location.objects.filter(bounding_polygon__covers=point)
                    .annotate(distance=Distance("coordinates", point))
                    .order_by("distance", "location_id")
                    .values_list("location_id", "country_code")
                    .first()
                )
                if not location_data:
                    logger.error(
                        "No location matched for property %s (latitude=%s, longitude=%s)",
                        row["property_id"],
                        row["latitude"],
                        row["longitude"],
                    )

                property_scores = scores.get(row["property_id"], [])

                average_rating = (
                    (sum(property_scores) / Decimal(len(property_scores))).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    )
                    if property_scores
                    else None
                )

                property_obj = RentalProperty(
                    property_id=row["property_id"],
                    property_name=row["property_name"],
                    usd_price=row["usd_price"],
                    coordinates=point,
                    number_of_bedrooms=row["number_of_bedrooms"],
                    number_of_bathrooms=row["number_of_bathrooms"],
                    average_rating=average_rating,
                    location_id=location_data[0] if location_data else None,
                    country_code=location_data[1] if location_data else None,
                    policy=details_data.get(row["property_id"], {}).get("policy", {}),
                    amenities=details_data.get(row["property_id"], {}).get("amenities", []),
                    images=images[:5],  # Limit to 5 images
                    feature_image=images[0] if images else None,
                )
                properties_list.append(property_obj)

            with transaction.atomic():
                RentalProperty.objects.bulk_create(
                    properties_list,
                    update_conflicts=True,
                    update_fields=[
                        "property_name",
                        "usd_price",
                        "coordinates",
                        "number_of_bedrooms",
                        "number_of_bathrooms",
                        "average_rating",
                        "location_id",
                        "country_code",
                        "policy",
                        "amenities",
                        "images",
                        "feature_image",
                        "updated_at",
                    ],
                    unique_fields=["property_id"],
                )
                Review.objects.bulk_create(
                    review_list,
                    update_conflicts=True,
                    update_fields=[
                        "reviewer_name",
                        "short_description",
                        "review_score",
                        "checkin_date",
                        "checkout_date",
                        "review_date",
                        "updated_at",
                    ],
                    unique_fields=["review_id"],
                )
                PropertyImage.objects.bulk_create(
                    property_images,
                    update_conflicts=True,
                    update_fields=[
                        "label",
                        "height",
                        "width",
                        "updated_at",
                    ],
                    unique_fields=["property_id", "url"],
                )
        self.stdout.write(self.style.SUCCESS(f"Successfully imported data from {import_dir}"))
