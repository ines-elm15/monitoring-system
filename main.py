#!/usr/bin/env python3
"""
main.py — Point d'entrée principal de SYSAMS
"""
import subprocess
import re
import sys
import logging
from pathlib import Path

from storage import insert_stats, init_db, delete_old_stats
from config import SONDE_CPU_RAM, SONDE_DISK, SONDE_USERS, RETENTION_DAYS
import alerte_cert

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


def run_probe(command: list, name: str) -> str | None:
    """
    Exécute une sonde en subprocess avec un chemin absolu.
    Retourne le stdout ou None en cas d'erreur.
    """
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30          # évite un hang infini
        )
        if result.returncode != 0:
            logger.error("Sonde '%s' a retourné code %d : %s",
                         name, result.returncode, result.stderr.strip())
            return None
        return result.stdout
    except subprocess.TimeoutExpired:
        logger.error("Sonde '%s' : timeout dépassé.", name)
    except FileNotFoundError:
        logger.error("Sonde '%s' introuvable : %s", name, command[0])
    except OSError as e:
        logger.error("Sonde '%s' : erreur OS : %s", name, e)
    return None


def parse_float(output: str, pattern: str, name: str) -> float | None:
    """Extrait un float via regex, logue si absent."""
    if output is None:
        return None
    match = re.search(pattern, output)
    if not match:
        logger.error("Impossible de parser '%s' dans la sortie de la sonde.", name)
        return None
    try:
        return float(match.group(1))
    except ValueError:
        logger.error("Valeur non numérique pour '%s' : %r", name, match.group(1))
        return None


def parse_str(output: str, pattern: str, name: str) -> str | None:
    """Extrait une chaîne via regex, logue si absente."""
    if output is None:
        return None
    match = re.search(pattern, output)
    if not match:
        logger.error("Impossible de parser '%s' dans la sortie de la sonde.", name)
        return None
    return match.group(1)


def main() -> int:
    init_db()

    #Sondes
    cpu_ram_output   = run_probe([sys.executable, str(SONDE_CPU_RAM)],  "cpu+ram")
    disk_output      = run_probe(["bash", str(SONDE_DISK)],              "disk")
    users_procs_output = run_probe([sys.executable, str(SONDE_USERS)],  "users+procs")

    #Parsing 
    cpu   = parse_float(cpu_ram_output,    r'CPU:\s*([\d.]+)%',            "cpu")
    ram   = parse_float(cpu_ram_output,    r'RAM:\s*([\d.]+)%',            "ram")
    disk  = parse_str  (disk_output,       r'Disk usage on / :\s*(\S+)',   "disk")
    users = parse_float(users_procs_output, r'Users connected:\s*(\d+)',   "users")
    procs = parse_float(users_procs_output, r'Processes:\s*(\d+)',         "procs")

    #Insertion DB (seulement si toutes les métriques sont disponibles)
    if None in (cpu, ram, disk, users, procs):
        logger.error("Données incomplètes — insertion en base annulée.")
        return 1

    insert_stats(cpu, ram, int(users), int(procs), disk)

    # ── Scraping CERT
    try:
        alerte_cert.fetch_last_alert()
    except Exception as e:
        logger.error("Erreur lors du scraping CERT : %s", e)

    #Nettoyage
    delete_old_stats(days=RETENTION_DAYS)

    logger.info("Monitoring terminé et stocké.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
