"""Build the Phase 6 analytical database and export each query result."""
import csv
import logging
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
SQL = ROOT / "sql"
OUTPUT = ROOT / "reports/insights/sql"
DB = DATA / "marketplace_analytics.sqlite"


def load_table(db: sqlite3.Connection, table: str) -> int:
    columns = [row[1] for row in db.execute(f"PRAGMA table_info({table})")]
    placeholders = ", ".join("?" for _ in columns)
    with (DATA / f"{table}.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(columns) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{table}.csv is missing {sorted(missing)}")
        rows = (tuple(row[col] or None for col in columns) for row in reader)
        cursor = db.executemany(f"INSERT INTO {table} VALUES ({placeholders})", rows)
    return cursor.rowcount


def export(cursor: sqlite3.Cursor, destination: Path) -> int:
    with destination.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([col[0] for col in cursor.description])
        count = 0
        for row in cursor:
            writer.writerow(row)
            count += 1
    return count


def build() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DATA) as temp:
        stage = Path(temp)
        with closing(sqlite3.connect(stage / DB.name)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript((SQL / "schema.sql").read_text(encoding="utf-8"))
            for table in ("products", "reviews"):
                count = load_table(db, table)
                logging.info("%s: %s", table, f"{count:,}")
            checks = (SQL / "data_quality.sql").read_text(encoding="utf-8")
            failures = [row for row in db.execute(checks) if row[1]]
            if failures or db.execute("PRAGMA foreign_key_check").fetchall():
                raise ValueError(f"Failed database validation: {failures}")
            export(db.execute(checks), stage / "quality_checks.csv")
            sql = (SQL / "business_analysis.sql").read_text(encoding="utf-8")
            blocks = re.split(r"^-- (\d{2}_\w+) \| [^\n]+\n", sql, flags=re.MULTILINE)
            for name, query in zip(blocks[1::2], blocks[2::2]):
                export(db.execute(query), stage / f"{name}.csv")
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("SQLite integrity check failed.")
        (stage / DB.name).replace(DB)
        for result in stage.glob("*.csv"):
            result.replace(OUTPUT / result.name)
    print(f"Phase 6 complete: {len(blocks[1::2])} business queries exported.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    build()
