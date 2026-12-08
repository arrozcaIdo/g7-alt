import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from package import create_archive

ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_archive_omits_development_files_and_preserves_samples(self):
        source_sample = ROOT / "transcripts" / "anomalies" / "01_lf_dot.txt"
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "project.zip"
            create_archive(archive_path)

            with ZipFile(archive_path) as archive:
                names = archive.namelist()

                for excluded in (".git/", ".venv/", "backup/", "__pycache__/"):
                    self.assertFalse(any(name.startswith(excluded) for name in names))
                self.assertFalse(any(name.endswith((".pyc", ".pyo")) for name in names))
                self.assertIn("app.py", names)
                self.assertEqual(
                    archive.read("transcripts/anomalies/01_lf_dot.txt"),
                    source_sample.read_bytes(),
                )


if __name__ == "__main__":
    unittest.main()
