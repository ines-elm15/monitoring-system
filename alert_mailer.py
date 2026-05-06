#!/usr/bin/env python3
"""
alert_mailer.py — Détection de crise et envoi d'alerte e-mail
"""
import smtplib
import logging
from email.mime.text import MIMEText
from email.utils import parseaddr

from config import (
    SMTP_HOST, SMTP_PORT, MAIL_FROM, MAIL_TO,
    MAX_MAIL_LEN, CPU_THRESHOLD, RAM_THRESHOLD, DISK_THRESHOLD
)

logger = logging.getLogger(__name__)


def _parse_metric(value, name: str) -> float | None:
    """Convertit cpu/ram/disk en float. Accepte int, float, str avec '%'."""
    try:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            return float(value.strip().rstrip('%'))
        logger.warning("Métrique '%s' ignorée : type inattendu (%s)", name, type(value))
        return None
    except ValueError:
        logger.warning("Métrique '%s' ignorée : valeur non parsable (%r)", name, value)
        return None


def _sanitize_message(message: str) -> str:
    """Supprime les caractères de contrôle et tronque si nécessaire."""
    cleaned = "".join(
        c for c in message
        if c in ("\n", "\t") or (32 <= ord(c) < 127)
    )
    if len(cleaned) > MAX_MAIL_LEN:
        cleaned = cleaned[:MAX_MAIL_LEN] + "\n[message tronqué]"
    return cleaned


def check_crisis_and_alert(cpu, ram, disk) -> bool:
    """
    Vérifie les seuils critiques et envoie une alerte si nécessaire.
    Retourne True si une crise a été détectée.
    """
    reasons = []

    cpu_val = _parse_metric(cpu, "cpu")
    if cpu_val is not None and cpu_val > CPU_THRESHOLD:
        reasons.append(f"CPU > {CPU_THRESHOLD:.0f}% ({cpu_val:.1f}%)")

    ram_val = _parse_metric(ram, "ram")
    if ram_val is not None and ram_val > RAM_THRESHOLD:
        reasons.append(f"RAM > {RAM_THRESHOLD:.0f}% ({ram_val:.1f}%)")

    disk_val = _parse_metric(disk, "disk")
    if disk_val is not None and disk_val >= DISK_THRESHOLD:
        reasons.append(f"Disque >= {DISK_THRESHOLD:.0f}% ({disk_val:.1f}%)")

    if reasons:
        logger.warning("Crise détectée : %s", reasons)
        send_alert_mail("\n".join(reasons))
        return True

    return False


def send_alert_mail(message: str) -> bool:
    """Envoie un e-mail d'alerte. Retourne True si succès."""
    if not parseaddr(MAIL_FROM)[1] or not parseaddr(MAIL_TO)[1]:
        logger.error("Adresse e-mail invalide (FROM=%s, TO=%s)", MAIL_FROM, MAIL_TO)
        return False

    safe_body = f"CRISE !\n\n{_sanitize_message(message)}"
    msg = MIMEText(safe_body, _charset="utf-8")
    msg['Subject'] = 'ALERTE : Monitoring Serveur'
    msg['From']    = MAIL_FROM
    msg['To']      = MAIL_TO

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.send_message(msg)
        logger.info("Alerte e-mail envoyée à %s", MAIL_TO)
        return True
    except smtplib.SMTPException as e:
        logger.error("Erreur SMTP : %s", e)
    except OSError as e:
        logger.error("Impossible de joindre %s:%d : %s", SMTP_HOST, SMTP_PORT, e)

    return False
