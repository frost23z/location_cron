# Location Cron

A Django project for importing and managing location data in PostgreSQL/PostGIS. It provides a custom management command to load location records from CSV files, supporting both default and custom file paths. A second app, `rental_property_cron`, extracts rental property listings from a ZIP file and imports them into PostgreSQL.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs the pinned Python version for you)
- [Docker](https://docs.docker.com/get-docker/) with Docker Compose
- [just](https://just.systems/) (optional, for the shortcut commands)
- GDAL, GEOS and PROJ system libraries (required by `django.contrib.gis` when running Django on your machine, for example `brew install gdal` on macOS or `apt install gdal-bin libgdal-dev` on Debian/Ubuntu)

## Getting started

1. **Install dependencies**

   ```bash
   uv sync
   ```

2. **Start PostgreSQL**

   ```bash
   just up          # or: docker compose up -d
   ```

3. **Apply migrations**

   ```bash
   uv run python manage.py migrate
   ```

4. **Import the locations**

   ```bash
   uv run python manage.py import_locations
   ```

5. **(Optional) Browse locations in the admin**

   ```bash
   uv run python manage.py createsuperuser
   uv run python manage.py runserver
   ```

   Then open <http://127.0.0.1:8000/admin/> and log in.

## Admin

`Location` is registered in the Django admin using `GISModelAdmin`, which shows `coordinates` and `bounding_polygon` on an interactive map. The list view shows ID, name, city, state, country code and last update, and can be searched by name, city or state. `created_at` and `updated_at` are read-only.

The rental property models (`RentalProperty`, `Review`, `PropertyImage`) are registered too. Every list view shows `created_at` and `updated_at`, so you can see when each row was created and last changed.

## Importing locations

```bash
uv run python manage.py import_locations [--csv-file PATH]
```

| Option       | Default                                        | Description                                                  |
| ------------ | ---------------------------------------------- | ------------------------------------------------------------ |
| `--csv-file` | `location_cron/app_data/dynamic/locations.csv` | CSV to import. Relative paths resolve from the project root. |

- Rows are written with a single `bulk_create` inside a transaction, so a failed import leaves the table unchanged.
- Existing rows (matched on `location_id`) are updated rather than duplicated, so the command is safe to re-run.
- The command exits with an error if the file does not exist.

## Rental property data

Property listings arrive as a ZIP file named `*_YYYYMMDD.zip`, containing `rental_property.csv`, `property_review.csv` and `property_details.json`.

1. **Extract the ZIP**

   ```bash
   uv run python manage.py extract_property_data PATH/TO/listings_YYYYMMDD.zip
   ```

   The files are extracted flat (no nested folders) into `rental_property_cron/app_data/dynamic/property_listing/YYYY-MM-DD/`.

2. **Import the data** (import the locations first, see above)

   ```bash
   uv run python manage.py import_property_data YYYY-MM-DD
   ```

### Tables

| Table              | Model            | Contents                                                                   |
| ------------------ | ---------------- | -------------------------------------------------------------------------- |
| `rental_property`  | `RentalProperty` | One row per property, with `policy`, `amenities`, and the first 5 `images` |
| `property_reviews` | `Review`         | One row per review, linked to a property                                   |
| `property_images`  | `PropertyImage`  | One row per image URL (all of them); `label`, `height`, `width` stay empty |

Every table has `created_at` and `updated_at`.

### How the import works

- `coordinates` is built from the CSV latitude and longitude.
- `location` and `country_code` come from the location whose `bounding_polygon` contains the property. If polygons overlap, the location with the closest point wins.
- For a property that is already stored, the location is only matched again when its new coordinates are more than 100 m from the stored ones (or when it has no location yet). Otherwise it keeps its current location. The coordinates themselves are always updated. A location change is logged at INFO level.
- If no location contains a property, `location` and `country_code` stay empty and an error is logged (`No location matched for property ...`). Logs go to the console and to `logs/import_property_data.log`.
- `average_rating` is the mean of all the property's review scores, rounded to 2 decimals: the reviews already stored plus the ones in the file. A review whose `review_id` is already stored counts once, with the new score. It is empty for properties with no reviews.
- `feature_image` is the first image URL.
- `synced` is `False` for new rows and is never changed by the import.
- Re-running is safe: rows are inserted or updated by their key (`property_id`, `review_id`, or `property_id` + `url`), so nothing is duplicated. Every row in the file gets a new `updated_at`.
- Everything runs in one transaction, so a failed import leaves the tables unchanged.
- The import never deletes rows. Anything removed from a later file stays in the database.

## Database

Docker Compose runs a `postgis/postgis:18-3.7` container named `cron_intro` with a persistent volume.

| Setting  | Value       |
| -------- | ----------- |
| Host     | `localhost` |
| Port     | `5432`      |
| Database | `location`  |
| User     | `postgres`  |
| Password | `postgres`  |

All credentials are hardcoded in `compose.yaml` and `core/settings.py`.

### Just commands

| Command            | Alias        | Action                                            |
| ------------------ | ------------ | ------------------------------------------------- |
| `just db-up`       | `just up`    | Start the database                                |
| `just db-down`     | `just down`  | Stop the database (data is kept)                  |
| `just db-up-fresh` | `just fresh` | Stop, **delete the data volume**, and start again |

## Project structure

```text
.
├── core/                      # Django project (settings, urls, asgi/wsgi)
├── location_cron/             # Main app
│   ├── admin.py               # Location admin
│   ├── app_data/dynamic/      # Bundled locations.csv
│   ├── management/commands/   # import_locations command
│   ├── migrations/
│   ├── models.py              # Location model
│   └── ...
├── rental_property_cron/      # Rental property app
│   ├── app_data/dynamic/      # Extracted property_listing/<date>/ files
│   ├── management/commands/   # extract_property_data, import_property_data
│   ├── migrations/
│   ├── models.py              # RentalProperty, Review, PropertyImage
│   └── ...
├── compose.yaml               # PostgreSQL service
├── justfile                   # Docker command shortcuts
├── manage.py
├── pyproject.toml             # Dependencies and tool configuration
└── uv.lock
```

## Development

The repository also includes a `.pre-commit-config.yaml` which can be run with [prek](https://prek.j178.dev/). Prek is not a project dependency, so install it separately, then enable the hooks:

```bash
prek install
```

The hooks run whitespace and file checks, `yamlfmt`, `pyproject-fmt`, Ruff (lint with autofix and format) and Pyrefly.
