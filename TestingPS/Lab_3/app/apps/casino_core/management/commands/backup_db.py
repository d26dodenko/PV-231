import os
from datetime import datetime
from io import StringIO

from django.conf import settings
from django.core.management import BaseCommand, call_command


class Command(BaseCommand):
    help = "Create JSON backup into ./backups folder (Django dumpdata)."

    def add_arguments(self, parser):
        parser.add_argument("--apps", nargs="*", default=[
            "accounts",
            "casino_core",
            "games",
            "bots",
        ])
        parser.add_argument("--indent", type=int, default=2)

    def handle(self, *args, **options):
        apps = options["apps"]
        indent = int(options["indent"])

        root = settings.BASE_DIR
        backups_dir = os.path.join(root, "backups")
        os.makedirs(backups_dir, exist_ok=True)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"backup_{ts}.json"
        path = os.path.join(backups_dir, filename)

        out = StringIO()
        call_command(
            "dumpdata",
            *apps,
            indent=indent,
            natural_foreign=True,
            natural_primary=True,
            stdout=out,
        )

        with open(path, "w", encoding="utf-8") as f:
            f.write(out.getvalue())

        self.stdout.write(self.style.SUCCESS(f"Backup created: {path}"))
