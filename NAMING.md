# Repository Naming Conventions

This document codifies the naming conventions used across the MVP repository. They follow common practices at large engineering organizations, balancing readability and alignment with language-specific style guides.

## Global Principles

1. **Lowercase words** for all directory and file names unless a language/tool requires casing (e.g., `Dockerfile`).
2. **Prefer hyphenated words** (`data-pipeline`) for directories, docs, and infrastructure folders. Hyphens read well in URLs and CLIs.
3. **Use snake_case** (`data_loader.py`) for Python modules/packages to comply with PEP 8. This includes package directories inside `src/` trees.
4. **Keep names descriptive** and stable—describe responsibility rather than implementation detail.
5. **Avoid abbreviations** unless they are industry standard (e.g., `api`, `mlflow`).
6. **Mirror structure**: tests, configs, and docs should mirror their target module/service naming.

## Directory Guidelines

- Top-level services/apps (e.g., `mlflow`, `verification`, `ingestion-validation`) use hyphenated lowercase names.
- Python packages may live inside those folders and keep snake_case to match import paths (e.g., `ingestion-validation/src/openaq_client.py`).
- Temporary artifacts belong in `tmp/` or `.cache/` which are gitignored.

## File Guidelines

- Documentation: `README.md`, `RUNBOOK.md`, `NAMING.md`, plus feature-specific docs like `phase0-verification.md` using hyphenated names.
- Configuration: `docker-compose.yml`, `<service>.env`, `settings.yaml`—all lowercase with hyphens/underscores according to tool expectations.
- Scripts: `bin/sync-data.sh`, `scripts/refresh_model.py` (snake_case for Python).
- Tests: `tests/unit/test_<module>.py` to mirror package structure.

## Data & Artifact Paths

- Local/S3 data partitions follow `component/city=<name>/dt=YYYY-MM-DD/` to align with Glue/Athena expectations.
- Generated build assets stay under `build/` or `dist/`.

## Enforcement

- When adding new folders/files, apply these rules in PR descriptions.
- During reviews, flag names that deviate without justification.
