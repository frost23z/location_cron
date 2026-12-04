import logging

from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point

from location_cron.models import Location
from rental_property_cron.models import RentalProperty

RELOCATION_THRESHOLD_METERS = 100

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


def resolve_location(
    property_id: str, point: Point, existing: RentalProperty | None
) -> tuple[int, str | None] | None:
    if existing is None or existing.location_id is None:
        location = find_location(property_id, point)
        if location:
            reason = "is new" if existing is None else "had no location"
            logger.info("Property %s %s: location %s assigned", property_id, reason, location[0])
        return location

    moved = (
        RentalProperty.objects.filter(pk=property_id)
        .annotate(moved=Distance("coordinates", point))
        .values_list("moved", flat=True)
        .get()
        .m
    )

    if moved <= RELOCATION_THRESHOLD_METERS:
        logger.debug(
            "Property %s moved %.0f m (within %d m): location %s kept",
            property_id,
            moved,
            RELOCATION_THRESHOLD_METERS,
            existing.location_id,
        )
        return existing.location_id, existing.country_code

    location = find_location(property_id, point)
    if not location:
        logger.warning(
            "Property %s moved %.0f m (beyond %d m) but no new location found: location %s kept",
            property_id,
            moved,
            RELOCATION_THRESHOLD_METERS,
            existing.location_id,
        )
        return existing.location_id, existing.country_code

    if location[0] != existing.location_id:
        logger.info(
            "Property %s moved %.0f m: location %s -> %s",
            property_id,
            moved,
            existing.location_id,
            location[0],
        )
    else:
        logger.debug(
            "Property %s moved %.0f m: location %s unchanged",
            property_id,
            moved,
            existing.location_id,
        )
    return location
