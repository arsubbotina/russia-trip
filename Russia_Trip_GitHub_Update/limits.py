"""Keep a shared daily quota for AI requests without user accounts."""

import sqlite3
import time
from contextlib import closing
from pathlib import Path

from settings import CONFIG, ROOT

DB_PATH = Path(CONFIG.get("APP_DATA_DIR") or ROOT / "instance") / "usage.db"
DAY_SECONDS = 86400
DAILY_LIMIT = 80
BURST_LIMIT = 12
BURST_SECONDS = 600


def reserve_ai_request(daily_limit=DAILY_LIMIT):
    now = int(time.time())
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH, timeout=5)) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS ai_usage (
                period INTEGER NOT NULL,
                expires INTEGER NOT NULL,
                used INTEGER NOT NULL,
                PRIMARY KEY (period, expires)
            )
        """)
        db.execute("DELETE FROM ai_usage WHERE expires <= ?", (now,))
        for period, limit in ((DAY_SECONDS, daily_limit), (BURST_SECONDS, BURST_LIMIT)):
            expires = (now // period + 1) * period
            changed = db.execute("""
                INSERT INTO ai_usage (period, expires, used) VALUES (?, ?, 1)
                ON CONFLICT(period, expires) DO UPDATE SET used = used + 1 WHERE used < ?
            """, (period, expires, limit))
            if changed.rowcount == 0:
                db.rollback()
                return False
    return True
