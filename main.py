"""Compatibility entry point for the installed CLIMATE CLI."""

from climate_migration.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
