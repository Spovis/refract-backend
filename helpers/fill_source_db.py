import csv
import sqlite3
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB_PATH = ROOT_DIR / "source.db"
SOURCE_CSV_PATH = ROOT_DIR / "lightcast_slugs.csv"


def load_source_rows():
    rows = []

    with SOURCE_CSV_PATH.open(newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        for item_id, row in enumerate(reader, start=1):
            slug = (row.get("slug") or "").strip()
            platform = (row.get("platform") or "").strip()
            location = (row.get("location") or "").strip()
            text = (row.get("text") or "").strip()
            if not slug or not platform or not location or not text:
                continue

            rows.append((item_id, slug, platform, location, text))

    return rows


def main():
    conn = sqlite3.connect(SOURCE_DB_PATH)
    conn.execute("DROP TABLE IF EXISTS source")
    conn.execute(
        """
CREATE TABLE IF NOT EXISTS source (
    item_id INTEGER PRIMARY KEY,
    slug TEXT NOT NULL,
    platform TEXT NOT NULL,
    location TEXT NOT NULL,
    text TEXT DEFAULT NULL
);
"""
    )

    source_rows = load_source_rows()
    conn.execute("DELETE FROM source")
    conn.executemany(
        """
        INSERT OR REPLACE INTO source
            (item_id, slug, platform, location, text)
        VALUES (?, ?, ?, ?, ?)
        """,
        source_rows,
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
