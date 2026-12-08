"""Create a project archive without local development files."""

import argparse
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_ARCHIVE = Path("dist") / "g7-alt.zip"
EXCLUDED_DIRECTORIES = {".git", ".venv", "backup", "__pycache__", "dist"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".zip"}


def create_archive(destination: Path = DEFAULT_ARCHIVE) -> Path:
    """Write the project files to a ZIP, omitting development artifacts."""
    destination = Path(destination)
    if not destination.is_absolute():
        destination = PROJECT_ROOT / destination
    destination = destination.resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for current, directories, filenames in os.walk(PROJECT_ROOT):
            directories[:] = sorted(
                name for name in directories if name not in EXCLUDED_DIRECTORIES
            )
            for filename in sorted(filenames):
                path = Path(current) / filename
                if (
                    path.resolve() == destination
                    or path.suffix.lower() in EXCLUDED_SUFFIXES
                ):
                    continue
                archive.write(path, path.relative_to(PROJECT_ROOT).as_posix())

    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_ARCHIVE,
        help="ZIP destination (relative paths are relative to the project root).",
    )
    args = parser.parse_args()
    print(f"Created project archive: {create_archive(args.output)}")
