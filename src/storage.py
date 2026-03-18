import json
import sqlite3
from datetime import datetime

from contracts import Discovery, Finding


class FindingStore:
    def __init__(self, db_path: str = "findings.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS discoveries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    parent_url TEXT,
                    status_code INTEGER,
                    content_type TEXT,
                    metadata_json TEXT,
                    discovered_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS findings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    finding_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    confidence TEXT NOT NULL,
                    metadata_json TEXT,
                    status TEXT NOT NULL DEFAULT 'new',
                    investigated INTEGER NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_findings_unique
                ON findings(url, finding_type, content, source)
            """)
            conn.commit()

    def add_discovery(self, discovery: Discovery):
        with self._connect() as conn:
            conn.execute("""
                INSERT INTO discoveries (
                    url, source_type, source_name, parent_url,
                    status_code, content_type, metadata_json, discovered_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                discovery.url,
                discovery.source_type,
                discovery.source_name,
                discovery.parent_url,
                discovery.status_code,
                discovery.content_type,
                json.dumps(discovery.metadata),
                discovery.discovered_at,
            ))
            conn.commit()

    def add_finding(self, finding: Finding):
        now = datetime.utcnow().isoformat()
        with self._connect() as conn:
            conn.execute("""
                INSERT OR IGNORE INTO findings (
                    url, finding_type, content, source, confidence,
                    metadata_json, status, investigated, notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'new', 0, '', ?, ?)
            """, (
                finding.url,
                finding.finding_type,
                finding.content,
                finding.source,
                finding.confidence,
                json.dumps(finding.metadata),
                now,
                now,
            ))
            conn.commit()

    def list_findings(self):
        with self._connect() as conn:
            rows = conn.execute("""
                SELECT id, url, finding_type, content, source,
                       confidence, status, investigated, notes,
                       created_at, updated_at
                FROM findings
                ORDER BY id DESC
            """).fetchall()
        return rows

    def update_finding(self, finding_id: int, status=None, investigated=None, notes=None):
        fields = []
        values = []

        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if investigated is not None:
            fields.append("investigated = ?")
            values.append(1 if investigated else 0)
        if notes is not None:
            fields.append("notes = ?")
            values.append(notes)

        fields.append("updated_at = ?")
        values.append(datetime.now(datetime.timezone.utc).isoformat())
        values.append(finding_id)

        with self._connect() as conn:
            conn.execute(f"UPDATE findings SET {', '.join(fields)} WHERE id = ?", values)
            conn.commit()

    def clear_findings(self):
        with self._connect() as conn:
            conn.execute("DELETE FROM findings")
            conn.commit()
    
    def clear_findings(self):
        with self._connect() as conn:
            conn.execute("DELETE FROM findings")
            conn.commit()