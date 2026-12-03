from django.contrib.gis import admin

from rental_property_cron.models import PropertyImage, RentalProperty, Review


@admin.register(RentalProperty)
class RentalPropertyAdmin(admin.GISModelAdmin):
    list_display = (
        "property_id",
        "property_name",
        "usd_price",
        "average_rating",
        "country_code",
        "location_id",
        "synced",
        "created_at",
        "updated_at",
    )
    search_fields = ("property_id", "property_name")
    autocomplete_fields = ("location",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("property_id",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "review_id",
        "property_id",
        "reviewer_name",
        "review_score",
        "review_date",
        "created_at",
        "updated_at",
    )
    search_fields = ("review_id", "property__property_id", "reviewer_name")
    autocomplete_fields = ("property",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("review_id",)


@admin.register(PropertyImage)
class PropertyImageAdmin(admin.ModelAdmin):
    list_display = ("id", "property_id", "url", "created_at", "updated_at")
    search_fields = ("property__property_id", "url")
    autocomplete_fields = ("property",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("id", "url", "property_id")
