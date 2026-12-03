from django.contrib.gis.db import models
from django.contrib.postgres.fields import ArrayField

from location_cron.models import Location


class RentalProperty(models.Model):
    property_id = models.CharField(max_length=20, primary_key=True)
    property_name = models.CharField(max_length=255)
    usd_price = models.DecimalField(max_digits=10, decimal_places=2)
    coordinates = models.PointField(geography=True, srid=4326, null=True, blank=True)
    number_of_bedrooms = models.PositiveSmallIntegerField()
    number_of_bathrooms = models.PositiveSmallIntegerField()
    average_rating = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    location = models.ForeignKey(
        Location,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rental_properties",
        db_column="location_id",
    )
    country_code = models.CharField(max_length=2, null=True, blank=True)
    policy = models.JSONField(default=dict, blank=True)
    amenities = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    images = ArrayField(models.URLField(max_length=500), size=5, default=list, blank=True)
    feature_image = models.URLField(max_length=500, null=True, blank=True)
    synced = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        db_table = "rental_property"
        verbose_name = "Rental property"
        verbose_name_plural = "Rental properties"

    def __str__(self) -> str:
        return f"{self.property_id} - {self.property_name}"


class Review(models.Model):
    review_id = models.CharField(max_length=20, primary_key=True)
    property = models.ForeignKey(
        RentalProperty,
        on_delete=models.CASCADE,
        related_name="reviews",
        db_column="property_id",
    )
    reviewer_name = models.CharField(max_length=255)
    short_description = models.CharField(max_length=500)
    review_score = models.DecimalField(max_digits=4, decimal_places=1)
    checkin_date = models.DateField()
    checkout_date = models.DateField()
    review_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        db_table = "property_reviews"
        verbose_name = "Review"
        verbose_name_plural = "Reviews"

    def __str__(self) -> str:
        return f"{self.review_id} ({self.property_id})"


class PropertyImage(models.Model):
    property = models.ForeignKey(
        RentalProperty,
        on_delete=models.CASCADE,
        related_name="property_images",
        db_column="property_id",
    )
    url = models.URLField(max_length=500, primary_key=True)
    label = models.CharField(max_length=255, null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        db_table = "property_images"
        verbose_name = "Property image"
        verbose_name_plural = "Property images"
        constraints = (
            models.UniqueConstraint(fields=["property", "url"], name="unique_property_image_url"),
        )

    def __str__(self) -> str:
        return f"{self.property_id}: {self.url}"
