import os
from pathlib import Path

from django.conf import settings
from django.core.management import BaseCommand, call_command


class Command(BaseCommand):
    help = "Restore DB from a JSON backup in ./backups using loaddata."

    def add_arguments(self, parser):
        parser.add_argument("--file", type=str, default="", help="Backup filename inside ./backups")
        parser.add_argument("--latest", action="store_true", help="Use latest backup file")
        parser.add_argument("--flush", action="store_true", help="Flush database before restore")

    def handle(self, *args, **options):
        backups_dir = Path(settings.BASE_DIR) / "backups"
        if not backups_dir.exists():
            raise SystemExit("backups folder not found")

        filename = options["file"].strip()
        use_latest = bool(options["latest"])
        do_flush = bool(options["flush"])

        if not filename:
            if not use_latest:
                raise SystemExit("Use --file <name> or --latest")
            files = sorted(backups_dir.glob("backup_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
            if not files:
                raise SystemExit("No backup_*.json files found")
            path = files[0]
        else:
            path = backups_dir / filename
            if not path.exists():
                raise SystemExit(f"Backup file not found: {path}")

        if do_flush:
            call_command("flush", "--noinput")

        call_command("loaddata", str(path))
        self.stdout.write(self.style.SUCCESS(f"Restored from: {path}"))