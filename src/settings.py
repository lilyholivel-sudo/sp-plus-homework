from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATADIR = PROJECT_ROOT / "data" / "original"
DATABASE = PROJECT_ROOT / "output" / "sp.sqlite3"
