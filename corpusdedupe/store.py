'''SQLite-backed cache for paragraph shingles.'''
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterable

from .dedupe import Paragraph

SCHEMA = '''
CREATE TABLE IF NOT EXISTS paragraphs (
    source TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    text TEXT NOT NULL,
    shingles TEXT NOT NULL,
    PRIMARY KEY (source, ordinal)
)
'''


class Store:
    def __init__(self, path: Path) -> None:
        self.conn = sqlite3.connect(Path(path))
        self.conn.execute(SCHEMA)
        self.conn.commit()

    def load(self) -> list[Paragraph]:
        rows = self.conn.execute(
            'SELECT source, ordinal, text, shingles FROM paragraphs ORDER BY source, ordinal'
        )
        return [
            Paragraph(source, int(ordinal), text, frozenset(json.loads(shingles)))
            for source, ordinal, text, shingles in rows
        ]

    def replace(self, paragraphs: Iterable[Paragraph]) -> None:
        rows = [
            (item.source, item.ordinal, item.text, json.dumps(sorted(item.shingles)))
            for item in paragraphs
        ]
        with self.conn:
            self.conn.execute('DELETE FROM paragraphs')
            self.conn.executemany(
                'INSERT INTO paragraphs (source, ordinal, text, shingles) VALUES (?, ?, ?, ?)',
                rows,
            )

    def close(self) -> None:
        self.conn.close()
