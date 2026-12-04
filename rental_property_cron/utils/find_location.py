import logging

from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point

from location_cron.models import Location

logger = logging.getLogger("import_property_data")


def find_location(property_id: str, point: Point) -> tuple[int, str] | None:
    location = (
        Location.objects.filter(bounding_polygon__covers=point)
        .annotate(distance=Distance("coordinates", point))
        .order_by("distance", "location_id")
        .values_list("location_id", "country_code")
        .first()
    )
    if not location:
        logger.error(
            "No location matched for property %s (latitude=%s, longitude=%s)",
            property_id,
            point.y,
            point.x,
        )
    return location
