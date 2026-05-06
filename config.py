"""
config.py :  Configuration du projet
"""
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Répertoire de base du projet
BASE_DIR = Path(__file__).resolve().parent

# Chargement du fichier .env 
_env_path = BASE_DIR / ".env"
if not _env_path.exists():
    raise FileNotFoundError(
        f"Fichier .env introuvable : {_env_path}\n"
        "Copie .env.example en .env et remplis les valeurs."
    )
load_dotenv(_env_path)

logger = logging.getLogger(__name__)


def _get(key: str, default: str | None = None, required: bool = False) -> str:
    """Lit une variable d'env, lève une erreur si requise et absente."""
    value = os.getenv(key, default)
    if required and not value:
        raise EnvironmentError(f"Variable d'environnement manquante : {key}")
    return value


#Base de données 
DB_PATH = BASE_DIR / "monitoring.db"

#Sondes 
SONDE_CPU_RAM = BASE_DIR / "sonde_cpu+ram.py"
SONDE_DISK    = BASE_DIR / "sonde_disk.sh"
SONDE_USERS   = BASE_DIR / "sonde_user+process.py"

#SMTP 
SMTP_HOST  = _get("SMTP_HOST",  "localhost")
SMTP_PORT  = int(_get("SMTP_PORT", "25"))
MAIL_FROM  = _get("MAIL_FROM",  required=True)
MAIL_TO    = _get("MAIL_TO",    required=True)
MAX_MAIL_LEN = 2000

# Seuils d'alerte 
CPU_THRESHOLD  = float(_get("CPU_THRESHOLD",  "90"))
RAM_THRESHOLD  = float(_get("RAM_THRESHOLD",  "90"))
DISK_THRESHOLD = float(_get("DISK_THRESHOLD", "95"))

#Rétention
RETENTION_DAYS = int(_get("RETENTION_DAYS", "7"))

# HTTP
HTTP_TIMEOUT = int(_get("HTTP_TIMEOUT", "10"))
CERT_URL     = "https://www.cert.ssi.gouv.fr/"
