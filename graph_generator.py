#!/usr/bin/env python3
"""
graph_generator.py : Génération des graphiques
"""
import sqlite3
import logging
from datetime import datetime
from pathlib import Path

import pygal

from config import DB_PATH, BASE_DIR

logger = logging.getLogger(__name__)

# Dossier de sortie des graphiques
GRAPH_DIR = BASE_DIR / "graphs"


def _fetch_rows(metric: str, limit: int = 20) -> list:
    """Récupère les dernières `limit` entrées pour une métrique donnée."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            f"SELECT timestamp, {metric} FROM stats ORDER BY timestamp DESC LIMIT ?",
            (limit,)
        )
        rows = cursor.fetchall()
    return list(reversed(rows))  # du plus ancien au plus récent


def _parse_timestamps(rows: list) -> list[str]:
    """Convertit les timestamps en labels HH:MM, ignore les malformés."""
    labels = []
    for row in rows:
        try:
            labels.append(
                datetime.strptime(row[0], '%Y-%m-%d %H:%M:%S').strftime('%H:%M')
            )
        except (ValueError, TypeError):
            logger.warning("Timestamp malformé ignoré : %r", row[0])
            labels.append("??:??")
    return labels


def generate_cpu_graph() -> Path | None:
    """Génère le graphique CPU et retourne le chemin du fichier SVG."""
    return _generate_line_graph(
        metric="cpu",
        title="CPU Usage (%)",
        label="CPU",
        filename="cpu_graph.svg"
    )


def generate_ram_graph() -> Path | None:
    """Génère le graphique RAM et retourne le chemin du fichier SVG."""
    return _generate_line_graph(
        metric="ram",
        title="RAM Usage (%)",
        label="RAM",
        filename="ram_graph.svg"
    )


def _generate_line_graph(metric: str, title: str, label: str, filename: str) -> Path | None:
    """
    Génère un graphique linéaire pour une métrique donnée.
    Retourne le chemin du fichier SVG ou None si pas de données.
    """
    rows = _fetch_rows(metric)

    if not rows:
        logger.warning("Aucune donnée disponible pour le graphique '%s'.", metric)
        return None

    timestamps = _parse_timestamps(rows)
    values = [row[1] for row in rows]

    GRAPH_DIR.mkdir(parents=True, exist_ok=True)
    output_path = GRAPH_DIR / filename

    chart = pygal.Line()
    chart.title = title
    chart.x_labels = timestamps
    chart.add(label, values)
    chart.render_to_file(str(output_path))

    logger.info("Graphique généré : %s", output_path)
    return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    generate_cpu_graph()
    generate_ram_graph()
