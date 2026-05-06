#!/usr/bin/env python3
"""
alerte_cert.py : Scraping de la dernière alerte du CERT-FR
"""
import logging
import sqlite3
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from config import DB_PATH, HTTP_TIMEOUT, CERT_URL

logger = logging.getLogger(__name__)


def fetch_last_alert() -> bool:
    """
    Récupère la dernière alerte CERT-FR et la stocke en base.
    Retourne True si succès.
    """
    try:
        response = requests.get(CERT_URL, timeout=HTTP_TIMEOUT)
        response.raise_for_status()          # lève une exception si 4xx/5xx
    except requests.exceptions.Timeout:
        logger.error("Timeout lors de l'accès à %s", CERT_URL)
        return False
    except requests.exceptions.HTTPError as e:
        logger.error("Erreur HTTP CERT-FR : %s", e)
        return False
    except requests.exceptions.RequestException as e:
        logger.error("Erreur réseau CERT-FR : %s", e)
        return False

    soup = BeautifulSoup(response.text, "html.parser")

    # vérifie chaque étape
    alert_section = soup.find("div", class_="col-md-8")
    if not alert_section:
        logger.error("Structure HTML CERT-FR inattendue : 'col-md-8' introuvable.")
        return False

    latest = alert_section.find("a")
    if not latest or not latest.get("href"):
        logger.error("Aucun lien trouvé dans la section d'alerte CERT-FR.")
        return False

    title = latest.get_text(strip=True)
    href  = latest["href"]

    # accepte que des chemins relatifs du domaine
    if href.startswith("http"):
        link = href
    else:
        link = "https://www.cert.ssi.gouv.fr" + href

    try:
        alert_response = requests.get(link, timeout=HTTP_TIMEOUT)
        alert_response.raise_for_status()
    except requests.exceptions.RequestException as e:
        logger.error("Erreur lors de la récupération de l'alerte '%s' : %s", title, e)
        return False

    alert_soup = BeautifulSoup(alert_response.text, "html.parser")
    body = alert_soup.find("div", class_="article-body")
    if not body:
        logger.warning("Contenu de l'alerte introuvable pour '%s'.", title)
        content = ""
    else:
        content = body.get_text(strip=True)

    save_alert(title, content)
    logger.info("Alerte CERT-FR enregistrée : %s", title)
    return True


def save_alert(title: str, content: str) -> None:
    """Insère une alerte en base avec un timestamp."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO alerts (timestamp, title, content) VALUES (?, ?, ?)",
            (timestamp, title, content)
        )
        conn.commit()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    fetch_last_alert()
