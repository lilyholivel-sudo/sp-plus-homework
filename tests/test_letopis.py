"""Проверки извлечения метаданных, обновления SQLite и запуска CLI."""

import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from src.letopis import Letopis


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "data" / "samples"


class LetopisTests(unittest.TestCase):
    def test_all_required_formats(self):
        files = sorted(SAMPLES.glob("sample.*"))
        self.assertEqual(len(files), 16)
        recorder = Letopis(data_dir=SAMPLES)
        for path in files:
            with self.subTest(format=path.suffix):
                result = recorder.collect_metadata(path)
                self.assertNotIn("metadata_error", result)
                self.assertEqual(result["path"], path.name)
                self.assertGreater(result["size"], 0)
                if path.suffix in {".jpg", ".png", ".gif", ".webp",
                                   ".mp4", ".mkv", ".mov", ".avi", ".webm"}:
                    self.assertEqual((result["width"], result["height"]), (64, 48))
                if path.suffix in {".mp4", ".mkv", ".mov", ".avi", ".webm"}:
                    self.assertGreater(float(result["duration_ms"]), 0)
                if path.suffix == ".docx":
                    self.assertEqual(result["paragraphs"], 1)
                if path.suffix == ".xlsx":
                    self.assertEqual(result["sheet_count"], 2)
                if path.suffix == ".pptx":
                    self.assertEqual(result["slide_count"], 1)
                if path.suffix == ".pdf":
                    self.assertEqual(result["page_count"], 1)
                if path.suffix == ".html":
                    self.assertEqual(result["title"], "Sample HTML")

    def test_rebuild_updates_and_removes_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            first = folder / "first.txt"
            second = folder / "second.txt"
            first.write_text("one", encoding="utf-8")
            second.write_text("two", encoding="utf-8")
            database = folder / "nested" / "result.sqlite3"
            recorder = Letopis(database_path=database, data_dir=folder)

            self.assertEqual(recorder.save_files([first, second]), 2)
            self.assertTrue(database.is_file())
            with closing(sqlite3.connect(database)) as connection:
                tables = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
                self.assertEqual(tables, [("letopis",)])
                old_size = connection.execute(
                    "SELECT size FROM letopis WHERE path='first.txt'"
                ).fetchone()[0]

            first.write_text("a much longer line", encoding="utf-8")
            self.assertEqual(recorder.save_files([first]), 1)
            with closing(sqlite3.connect(database)) as connection:
                rows = connection.execute("SELECT path, size FROM letopis").fetchall()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0][0], "first.txt")
                self.assertGreater(rows[0][1], old_size)

    def test_cli_with_custom_paths(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory:
            database = Path(directory) / "new" / "test.sqlite3"
            command = [sys.executable, str(ROOT / "sp.py"),
                       "--input", "data/samples",
                       "--output", str(database.relative_to(ROOT))]
            result = subprocess.run(command, cwd=ROOT, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute(
                    "SELECT count(*) FROM letopis"
                ).fetchone()[0], 16)
                self.assertEqual(connection.execute(
                    "SELECT count(*) FROM letopis WHERE metadata_error IS NOT NULL"
                ).fetchone()[0], 0)

    def test_help(self):
        result = subprocess.run([sys.executable, str(ROOT / "sp.py"), "--help"],
                                cwd=ROOT, capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"--input", result.stdout)
        self.assertIn(b"--output", result.stdout)


if __name__ == "__main__":
    unittest.main()
