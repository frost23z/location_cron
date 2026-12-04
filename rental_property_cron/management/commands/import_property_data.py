import logging
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from location_cron.models import Location
from rental_property_cron.models import PropertyImage, RentalProperty, Review
from rental_property_cron.utils.resolve_import_dir import load_files, resolve_import_dir

logger = logging.getLogger("import_property_data")


class Command(BaseCommand):
    help = "Import rental properties, reviews and images from an extracted property_listing/<date>"

    def add_arguments(self, parser):
        parser.add_argument("date", type=str, help="Folder to import, as YYYY-MM-DD")

    def handle(self, *args, **options):
        try:
            import_dir = resolve_import_dir(options["date"])
            raw_data = load_files(import_dir)
            self.stdout.write(self.style.SUCCESS(f"Importing data from {import_dir}"))
            logger.info("==========>Importing data from %s<==========", import_dir)
        except Exception as exc:
            raise CommandError(str(exc)) from exc

        review_list = []
        scores: defaultdict[str, list[Decimal]] = defaultdict(list)
        for review_row in raw_data.review_rows:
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
        for row in raw_data.property_rows:
            images = raw_data.details.get(row["property_id"], {}).get("images", [])
            property_images.extend(
                PropertyImage(property_id=row["property_id"], url=image_url) for image_url in images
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
                policy=raw_data.details.get(row["property_id"], {}).get("policy", {}),
                amenities=raw_data.details.get(row["property_id"], {}).get("amenities", []),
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
