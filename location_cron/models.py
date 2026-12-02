from django.contrib.gis.db import models


class Location(models.Model):
    location_id = models.PositiveIntegerField(primary_key=True)
    coordinates = models.PointField(
        geography=True,
        srid=4326,
        null=True,
        blank=True,
    )
    country_code = models.CharField(max_length=2)
    city = models.CharField(max_length=50)
    state = models.CharField(max_length=50)
    location_name = models.CharField(max_length=255)
    bounding_polygon = models.PolygonField(
        geography=True,
        srid=4326,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        db_table = "location"
        verbose_name = "Location"
        verbose_name_plural = "Locations"

    def __str__(self) -> str:
        return self.location_name
