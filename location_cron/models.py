from django.db import models


class Location(models.Model):
    location_id = models.PositiveIntegerField(primary_key=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    country_code = models.CharField(max_length=2)
    city = models.CharField(max_length=50)
    state = models.CharField(max_length=50)
    location_name = models.CharField(max_length=255)
    bounding_polygon = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        db_table = "location"
        verbose_name = "Location"
        verbose_name_plural = "Locations"

    def __str__(self) -> str:
        return self.location_name
