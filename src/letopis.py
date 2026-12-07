"""Collect file metadata and save the current directory snapshot to SQLite."""

import sqlite3
from pathlib import Path
from time import perf_counter

from . import info, settings
from .vseved import Vseved


class Letopis:
    """The only component that knows both metadata extractors and the database."""

    INTEGER_COLUMNS = {
        "size", "width", "height", "frames", "duration_ms", "overall_bit_rate",
        "audio_channels", "sample_rate", "paragraphs", "tables", "sections",
        "characters", "words", "lines", "sheet_count", "rows", "columns",
        "slide_count", "slide_width", "slide_height", "page_count",
        "pdf_encrypted", "links", "images", "headings",
    }
    REAL_COLUMNS = {"frame_rate", "page_width", "page_height"}

    def __init__(self, database_path=None, data_dir=None):
        self.database_path = Path(database_path or settings.DATABASE)
        self.data_dir = Path(data_dir or settings.DATADIR).resolve()
        extractor_columns = {
            name for member_name in dir(info) if member_name.startswith("get_")
            for name in getattr(getattr(info, member_name), "attr", [])
        }
        first = ["path", "ext", "size", "mtime", "ctime"]
        self.columns = first + sorted(extractor_columns - set(first) - {"metadata_error"}) + ["metadata_error"]

    def collect_metadata(self, path):
        """Return common and format-specific metadata for one file."""
        result = info.get_default(path)
        try:
            result["path"] = Path(path).resolve().relative_to(self.data_dir).as_posix()
        except ValueError:
            pass
        extension = result["ext"]
        extractor = getattr(info, f"get_{extension}", info.get_unknown)
        try:
            result.update(extractor(path))
        except Exception as error:
            result["metadata_error"] = f"{type(error).__name__}: {error}"
        return result

    def _create_table(self, connection):
        definitions = []
        for column in self.columns:
            kind = ("INTEGER" if column in self.INTEGER_COLUMNS else
                    "REAL" if column in self.REAL_COLUMNS else "TEXT")
            suffix = " PRIMARY KEY" if column == "path" else ""
            definitions.append(f'"{column}" {kind}{suffix}')
        connection.execute("DROP TABLE IF EXISTS letopis")
        connection.execute(f"CREATE TABLE letopis ({', '.join(definitions)})")

    def save_files(self, paths):
        """Replace the table with metadata for all supplied files."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        count = 0
        names = ", ".join(f'"{name}"' for name in self.columns)
        placeholders = ", ".join("?" for _ in self.columns)
        statement = f"INSERT INTO letopis ({names}) VALUES ({placeholders})"
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute("BEGIN")
            self._create_table(connection)
            for path in paths:
                record = self.collect_metadata(path)
                connection.execute(statement, [record.get(name) for name in self.columns])
                count += 1
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return count

    def run(self):
        """Run the complete workflow from the configured data directory."""
        if not self.data_dir.is_dir():
            raise FileNotFoundError(f"Папка с данными не найдена: {self.data_dir}")
        start = perf_counter()
        count = self.save_files(Vseved().provedi(self.data_dir))
        print(f"Итого обработано: {count} файлов.")
        print(f"Время работы: {perf_counter() - start:.2f} секунд.")
        print(f"База данных: {self.database_path}")
        return count
