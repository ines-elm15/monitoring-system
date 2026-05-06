#!/usr/bin/env python3
"""
storage.py — Gestion de la base de données SQLite
"""
import sqlite3
import logging
from datetime import datetime, timedelta

from config import DB_PATH

logger = logging.getLogger(__name__)


def init_db() -> None:
    """Crée les tables si elles n'existent pas encore."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript('''
            CREATE TABLE IF NOT EXISTS stats (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT    NOT NULL,
                cpu       REAL    NOT NULL,
                ram       REAL    NOT NULL,
                disk      TEXT    NOT NULL,
                users     INTEGER NOT NULL,
                processes INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS alerts (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT    NOT NULL,
                title     TEXT    NOT NULL,
                content   TEXT
            );
        ''')
    logger.info("Base de données initialisée : %s", DB_PATH)


def insert_stats(cpu: float, ram: float, users: int, processes: int, disk: str) -> None:
    """Insère une ligne de métriques dans la table stats."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO stats (timestamp, cpu, ram, disk, users, processes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (timestamp, cpu, ram, disk, users, processes)
        )
        conn.commit()
    logger.debug("Stats insérées : cpu=%.1f ram=%.1f disk=%s", cpu, ram, disk)


def delete_old_stats(days: int = 7) -> None:
    """Supprime les entrées de stats plus vieilles que `days` jours."""
    cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("DELETE FROM stats WHERE timestamp < ?", (cutoff,))
        conn.commit()
    logger.info("Nettoyage : %d entrée(s) supprimée(s) (> %d jours)", cursor.rowcount, days)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    init_db()
