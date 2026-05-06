#!/usr/bin/env python3
"""
tests/test_sysams.py — Tests unitaires de SYSAMS
Lancer avec : python -m pytest tests/ -v
"""
import sys
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

# Stub .env pour que config.py ne plante pas pendant les tests
os.environ.setdefault("MAIL_FROM", "test@localhost")
os.environ.setdefault("MAIL_TO",   "admin@localhost")

# Redirige DB_PATH vers un fichier temporaire avant tout import
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()

with patch("dotenv.load_dotenv"), \
     patch("pathlib.Path.exists", return_value=True):
    # On patche load_dotenv et l'existence du .env pour les imports
    pass

import pytest

# Ajoute le dossier parent au path pour les imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))



#  TESTS — alert_mailer.py


class TestParseMetric:
    """Tests de _parse_metric (validation des métriques CPU/RAM/Disk)"""

    def setup_method(self):
        # Import local pour isoler les tests
        with patch.dict(os.environ, {"MAIL_FROM": "a@b.com", "MAIL_TO": "c@d.com"}):
            with patch("dotenv.load_dotenv"), patch("pathlib.Path.exists", return_value=True):
                from alert_mailer import _parse_metric
                self._parse = _parse_metric

    def test_int_valide(self):
        assert self._parse(85, "cpu") == 85.0

    def test_float_valide(self):
        assert self._parse(72.5, "ram") == 72.5

    def test_string_avec_pourcent(self):
        assert self._parse("78%", "disk") == 78.0

    def test_string_sans_pourcent(self):
        assert self._parse("65", "cpu") == 65.0

    def test_string_invalide(self):
        assert self._parse("abc%", "cpu") is None

    def test_none(self):
        assert self._parse(None, "cpu") is None

    def test_type_inattendu(self):
        assert self._parse([], "cpu") is None


class TestSanitizeMessage:
    """Tests de _sanitize_message (nettoyage du corps du mail)"""

    def setup_method(self):
        with patch.dict(os.environ, {"MAIL_FROM": "a@b.com", "MAIL_TO": "c@d.com"}):
            with patch("dotenv.load_dotenv"), patch("pathlib.Path.exists", return_value=True):
                from alert_mailer import _sanitize_message
                self._sanitize = _sanitize_message

    def test_message_normal(self):
        assert self._sanitize("CPU > 90%") == "CPU > 90%"

    def test_message_trop_long(self):
        long_msg = "A" * 3000
        result = self._sanitize(long_msg)
        assert "[message tronqué]" in result
        assert len(result) <= 2020  # 2000 + texte de troncature

    def test_caracteres_de_controle(self):
        # Les caractères de contrôle (sauf \n \t) doivent être supprimés
        msg = "alerte\x00\x01valide"
        result = self._sanitize(msg)
        assert "\x00" not in result
        assert "\x01" not in result
        assert "alerte" in result
        assert "valide" in result

    def test_newlines_conserves(self):
        msg = "ligne1\nligne2\nligne3"
        assert self._sanitize(msg) == msg


class TestCheckCrisis:
    """Tests de check_crisis_and_alert"""

    def setup_method(self):
        with patch.dict(os.environ, {"MAIL_FROM": "a@b.com", "MAIL_TO": "c@d.com"}):
            with patch("dotenv.load_dotenv"), patch("pathlib.Path.exists", return_value=True):
                import alert_mailer
                self.module = alert_mailer

    def test_pas_de_crise(self):
        with patch.object(self.module, "send_alert_mail") as mock_mail:
            result = self.module.check_crisis_and_alert(50, 60, "70%")
            assert result is False
            mock_mail.assert_not_called()

    def test_crise_cpu(self):
        with patch.object(self.module, "send_alert_mail") as mock_mail:
            result = self.module.check_crisis_and_alert(95, 60, "70%")
            assert result is True
            mock_mail.assert_called_once()
            assert "CPU" in mock_mail.call_args[0][0]

    def test_crise_ram(self):
        with patch.object(self.module, "send_alert_mail") as mock_mail:
            result = self.module.check_crisis_and_alert(50, 92, "70%")
            assert result is True
            assert "RAM" in mock_mail.call_args[0][0]

    def test_crise_disk(self):
        with patch.object(self.module, "send_alert_mail") as mock_mail:
            result = self.module.check_crisis_and_alert(50, 60, "96%")
            assert result is True
            assert "Disque" in mock_mail.call_args[0][0]

    def test_crise_multiple(self):
        with patch.object(self.module, "send_alert_mail") as mock_mail:
            result = self.module.check_crisis_and_alert(95, 95, "96%")
            assert result is True
            body = mock_mail.call_args[0][0]
            assert "CPU" in body
            assert "RAM" in body
            assert "Disque" in body

    def test_metrique_invalide_ignoree(self):
        """Une métrique invalide ne doit pas faire crasher le programme."""
        with patch.object(self.module, "send_alert_mail") as mock_mail:
            result = self.module.check_crisis_and_alert("invalide", 60, "70%")
            assert result is False


#  TESTS — storage.py

class TestStorage:
    """Tests des fonctions de base de données"""

    def setup_method(self):
        """Crée une DB temporaire pour chaque test."""
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db_path = Path(self.tmp.name)

        with patch("dotenv.load_dotenv"), \
             patch("pathlib.Path.exists", return_value=True), \
             patch.dict(os.environ, {"MAIL_FROM": "a@b.com", "MAIL_TO": "c@d.com"}):
            import storage
            self.storage = storage

        # Redirige DB_PATH vers la DB temporaire
        self._orig_db = self.storage.DB_PATH
        self.storage.DB_PATH = self.db_path

    def teardown_method(self):
        self.storage.DB_PATH = self._orig_db
        os.unlink(self.db_path)

    def test_init_db_cree_les_tables(self):
        self.storage.init_db()
        with sqlite3.connect(self.db_path) as conn:
            tables = {r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )}
        assert "stats" in tables
        assert "alerts" in tables

    def test_insert_stats(self):
        self.storage.init_db()
        self.storage.insert_stats(cpu=45.0, ram=60.0, users=2, processes=150, disk="50%")
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT cpu, ram, disk FROM stats").fetchall()
        assert len(rows) == 1
        assert rows[0] == (45.0, 60.0, "50%")

    def test_delete_old_stats(self):
        self.storage.init_db()
        # Insère une entrée avec un vieux timestamp
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO stats (timestamp, cpu, ram, disk, users, processes) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("2000-01-01 00:00:00", 10.0, 20.0, "30%", 1, 50)
            )
            conn.commit()
        self.storage.delete_old_stats(days=7)
        with sqlite3.connect(self.db_path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM stats").fetchone()[0]
        assert count == 0



#  TESTS — main.py (parse helpers)

class TestMainParsers:
    """Tests des fonctions parse_float et parse_str de main.py"""

    def setup_method(self):
        with patch("dotenv.load_dotenv"), \
             patch("pathlib.Path.exists", return_value=True), \
             patch.dict(os.environ, {"MAIL_FROM": "a@b.com", "MAIL_TO": "c@d.com"}):
            from main import parse_float, parse_str
            self.parse_float = parse_float
            self.parse_str   = parse_str

    def test_parse_float_ok(self):
        assert self.parse_float("[...] CPU: 72.5%", r'CPU:\s*([\d.]+)%', "cpu") == 72.5

    def test_parse_float_absent(self):
        assert self.parse_float("rien ici", r'CPU:\s*([\d.]+)%', "cpu") is None

    def test_parse_float_output_none(self):
        assert self.parse_float(None, r'CPU:\s*([\d.]+)%', "cpu") is None

    def test_parse_str_ok(self):
        result = self.parse_str("Disk usage on / : 78%", r'Disk usage on / :\s*(\S+)', "disk")
        assert result == "78%"

    def test_parse_str_absent(self):
        assert self.parse_str("rien", r'Disk usage on / :\s*(\S+)', "disk") is None
