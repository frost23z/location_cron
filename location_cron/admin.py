from django.contrib.gis import admin

from location_cron.models import Location


@admin.register(Location)
class LocationAdmin(admin.GISModelAdmin):
    list_display = ("location_id", "location_name", "city", "state", "country_code", "updated_at")
    search_fields = ("location_name", "city", "state")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("location_id",)
