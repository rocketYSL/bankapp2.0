import hashlib
import hmac
import os
import sqlite3
from contextlib import closing
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bank.db')


class UserRepository:
    """Хранилище пользователей в SQLite."""

    def __init__(self, db_path=DB_PATH):
        """db_path -- путь к файлу базы данных. Таблица создаётся, если её ещё нет."""
        self.db_path = db_path
        self._create_table()

    def _connect(self):
        """Открывает соединение с базой."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row          # строки доступны по имени колонки
        return conn

    @staticmethod
    def _now():
        """Текущие дата и время в виде строки: 2026-11-08 22:15:03."""
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def _create_table(self):
        """Создаёт таблицу users и удобное представление users_view, если их ещё нет."""
        with closing(self._connect()) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    username      TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    salt          TEXT NOT NULL,
                    balance       INTEGER NOT NULL DEFAULT 0,
                    created_at    TEXT NOT NULL
                )
            """)
            self._add_missing_columns(conn)
            conn.execute("""
                CREATE VIEW IF NOT EXISTS users_view AS
                SELECT id                AS "№",
                       username          AS "Логин",
                       balance / 100.0   AS "Баланс, руб.",
                       created_at        AS "Дата регистрации"
                FROM users
            """)
            conn.commit()

    def _add_missing_columns(self, conn):
        """Если таблица создана старой версией (без created_at), добавляет колонку."""
        columns = [row['name'] for row in conn.execute("PRAGMA table_info(users)")]
        if 'created_at' not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN created_at TEXT")
            conn.execute("UPDATE users SET created_at = ? WHERE created_at IS NULL",
                         (self._now(),))

    @staticmethod
    def _hash_password(password, salt):
        """Возвращает хэш пароля (строка). salt -- случайные байты."""
        digest = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100_000)
        return digest.hex()

    def add_user(self, username, password):
        """Добавляет пользователя. Возвращает True, если создан, и False, если имя занято."""
        salt = os.urandom(16)
        password_hash = self._hash_password(password, salt)
        try:
            with closing(self._connect()) as conn:
                conn.execute(
                    "INSERT INTO users (username, password_hash, salt, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (username, password_hash, salt.hex(), self._now())
                )
                conn.commit()
            return True
        except sqlite3.IntegrityError:          # нарушено UNIQUE: такое имя уже есть
            return False

    def find_user(self, username):
        """Возвращает пользователя в виде словаря или None, если не найден."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT id, username, balance, created_at FROM users WHERE username = ?",
                (username,)
            ).fetchone()
        return dict(row) if row else None

    def check_password(self, username, password):
        """Проверяет логин и пароль. Возвращает True или False."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT password_hash, salt FROM users WHERE username = ?",
                (username,)
            ).fetchone()
        if row is None:
            return False
        expected = row['password_hash']
        actual = self._hash_password(password, bytes.fromhex(row['salt']))
        return hmac.compare_digest(expected, actual)