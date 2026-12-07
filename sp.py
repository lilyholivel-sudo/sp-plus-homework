"""Командная строка Скрепыш++."""

from argparse import ArgumentParser
from pathlib import Path

from src.letopis import Letopis


def main():
    parser = ArgumentParser(description="Собрать метаданные файлов в SQLite.")
    parser.add_argument("--input", type=Path, metavar="DIR", help="папка с файлами (по умолчанию data/original)")
    parser.add_argument("--output", type=Path, metavar="DB", help="файл базы SQLite (по умолчанию output/sp.sqlite3)")
    args = parser.parse_args()
    Letopis(database_path=args.output, data_dir=args.input).run()


if __name__ == "__main__":
    main()
