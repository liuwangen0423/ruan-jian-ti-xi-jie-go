from __future__ import annotations

import logging
from contextlib import contextmanager

from libs.common.config import DATABASE_URL

logger = logging.getLogger(__name__)


@contextmanager
def db_connection():
    if not DATABASE_URL:
        yield None
        return
    try:
        import psycopg
        conn = psycopg.connect(DATABASE_URL, autocommit=True)
    except Exception:
        logger.exception("database connection failed")
        yield None
        return

    try:
        yield conn
    finally:
        conn.close()
