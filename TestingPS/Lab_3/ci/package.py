import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def build(archive):
    source = Path("app")
    paths = [source / "manage.py", source / "pyproject.toml"]
    for directory in ("apps", "casino", "static", "templates"):
        root = source / directory
        if not root.is_dir():
            raise SystemExit(f"Missing application directory: {root}")
        paths.extend(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)

    archive.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "w", ZIP_DEFLATED) as package:
        for path in sorted(paths):
            if path.suffix == ".py":
                compile(path.read_bytes(), str(path), "exec")
            package.write(path, path.relative_to(source).as_posix())
    print(f"BUILD PASSED: {archive} ({len(paths)} files)")


def release(archive):
    with ZipFile(archive) as package:
        bad_file = package.testzip()
        if bad_file:
            raise SystemExit(f"Corrupted archive entry: {bad_file}")
        if "manage.py" not in package.namelist():
            raise SystemExit("Package is missing manage.py")

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_name("SHA256SUMS").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    print(f"RELEASE CANDIDATE PASSED: SHA-256 {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("build", "release"))
    stage = parser.parse_args().stage
    (build if stage == "build" else release)(Path("dist/casino.zip"))
