# Location Cron

A Django project for importing and managing location data in PostgreSQL. It provides a custom management command to load location records from CSV files, supporting both default and custom file paths.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs the pinned Python version for you)
- [Docker](https://docs.docker.com/get-docker/) with Docker Compose
- [just](https://just.systems/) (optional, for the shortcut commands)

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

## Database

Docker Compose runs a `postgres:18` container named `cron_intro` with a persistent volume.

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
│   ├── app_data/dynamic/      # Bundled locations.csv
│   ├── management/commands/   # import_locations command
│   ├── migrations/
│   ├── models.py              # Location model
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
