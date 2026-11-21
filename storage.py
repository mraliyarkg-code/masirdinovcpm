#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sqlite3
import json
import datetime
from datetime import datetime
from typing import Dict, Any, Optional, List

class Storage:
    def __init__(self, db_path="bot_storage.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (
                    user_id INTEGER PRIMARY KEY,
                    data_json TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS keys (
                    key TEXT PRIMARY KEY,
                    key_type TEXT,
                    data_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS key_usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT,
                    user_id INTEGER,
                    used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (key) REFERENCES keys(key)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS free_attempts (
                    user_id INTEGER PRIMARY KEY,
                    used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS total_users (
                    user_id INTEGER PRIMARY KEY
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS banned_users (
                    user_id INTEGER PRIMARY KEY
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS saved_accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    email TEXT,
                    password TEXT,
                    player_id TEXT,
                    name TEXT,
                    saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS bot_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS premium_access (
                    user_id INTEGER PRIMARY KEY,
                    expires_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # ★ НОВАЯ ТАБЛИЦА ДЛЯ МОНЕТИЗАЦИИ ★
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_entitlements (
                    user_id INTEGER PRIMARY KEY,
                    free_attempts_json TEXT DEFAULT '[]',
                    paid_attempts INTEGER DEFAULT 0,
                    monthly_quota INTEGER DEFAULT 0,
                    monthly_expires TIMESTAMP,
                    lifetime_unlimited BOOLEAN DEFAULT 0,
                    processed_payments_json TEXT DEFAULT '[]'
                )
            """)
            conn.commit()
    
    # ----- Сессии -----
    def get_session(self, user_id: int) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            row = conn.execute("SELECT data_json FROM user_sessions WHERE user_id=?", (user_id,)).fetchone()
        if row:
            return json.loads(row[0])
        return None
    
    def set_session(self, user_id: int, data: Dict[str, Any]):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO user_sessions (user_id, data_json, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
                (user_id, json.dumps(data))
            )
            conn.commit()
    
    def delete_session(self, user_id: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("DELETE FROM user_sessions WHERE user_id=?", (user_id,))
            conn.commit()
    
    def get_all_sessions(self) -> Dict[int, Dict[str, Any]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT user_id, data_json FROM user_sessions").fetchall()
        return {r[0]: json.loads(r[1]) for r in rows}
    
    # ----- Ключи -----
    def save_key(self, key: str, key_type: str, data: Dict[str, Any]):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO keys (key, key_type, data_json) VALUES (?, ?, ?)",
                (key, key_type, json.dumps(data))
            )
            conn.commit()
    
    def get_key(self, key: str) -> Optional[Dict[str, Any]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            row = conn.execute("SELECT key_type, data_json FROM keys WHERE key=?", (key,)).fetchone()
        if row:
            return {"key_type": row[0], **json.loads(row[1])}
        return None
    
    def delete_key(self, key: str):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("DELETE FROM keys WHERE key=?", (key,))
            conn.commit()
    
    def get_all_keys(self) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT key, key_type, data_json FROM keys").fetchall()
        return [{"key": r[0], "key_type": r[1], **json.loads(r[2])} for r in rows]
    
    # ----- Использование ключей -----
    def add_key_usage(self, key: str, user_id: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("INSERT INTO key_usage (key, user_id) VALUES (?, ?)", (key, user_id))
            conn.commit()
    
    def get_key_usage(self, key: str) -> List[int]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT user_id FROM key_usage WHERE key=?", (key,)).fetchall()
        return [r[0] for r in rows]
    
    def get_all_key_usage(self) -> Dict[str, List[int]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT key, user_id FROM key_usage").fetchall()
        result = {}
        for key, uid in rows:
            result.setdefault(key, []).append(uid)
        return result
    
    # ----- Free Attempts (старая логика) -----
    def has_free_attempt(self, user_id: int) -> bool:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            row = conn.execute("SELECT 1 FROM free_attempts WHERE user_id=?", (user_id,)).fetchone()
        return row is not None
    
    def use_free_attempt(self, user_id: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("INSERT OR REPLACE INTO free_attempts (user_id) VALUES (?)", (user_id,))
            conn.commit()
    
    def get_all_free_attempts(self) -> List[int]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT user_id FROM free_attempts").fetchall()
        return [r[0] for r in rows]
    
    # ----- Логи -----
    def add_log(self, user_id: int, action: str):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("INSERT INTO logs (user_id, action) VALUES (?, ?)", (user_id, action))
            conn.commit()
    
    def get_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute(
                "SELECT id, user_id, action, timestamp FROM logs ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [{"id": r[0], "user_id": r[1], "action": r[2], "timestamp": r[3]} for r in rows]
    
    # ----- Total Users -----
    def add_total_user(self, user_id: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("INSERT OR IGNORE INTO total_users (user_id) VALUES (?)", (user_id,))
            conn.commit()
    
    def get_total_users(self) -> List[int]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT user_id FROM total_users").fetchall()
        return [r[0] for r in rows]
    
    # ----- Banned Users -----
    def ban_user(self, user_id: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("INSERT OR REPLACE INTO banned_users (user_id) VALUES (?)", (user_id,))
            conn.commit()
    
    def unban_user(self, user_id: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("DELETE FROM banned_users WHERE user_id=?", (user_id,))
            conn.commit()
    
    def get_banned_users(self) -> List[int]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT user_id FROM banned_users").fetchall()
        return [r[0] for r in rows]
    
    # ----- Saved Accounts -----
    def save_account(self, user_id: int, email: str, password: str, player_id: str = None, name: str = None):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute(
                "INSERT INTO saved_accounts (user_id, email, password, player_id, name) VALUES (?, ?, ?, ?, ?)",
                (user_id, email, password, player_id, name)
            )
            conn.commit()
    
    def get_saved_accounts(self, user_id: int) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute(
                "SELECT email, password, player_id, name, saved_at FROM saved_accounts WHERE user_id=? ORDER BY saved_at DESC",
                (user_id,)
            ).fetchall()
        return [{"email": r[0], "password": r[1], "player_id": r[2], "name": r[3], "saved_at": r[4]} for r in rows]
    
    def get_all_saved_accounts(self) -> Dict[int, List[Dict[str, Any]]]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            rows = conn.execute("SELECT user_id, email, password, player_id, name, saved_at FROM saved_accounts ORDER BY saved_at DESC").fetchall()
        result = {}
        for r in rows:
            uid = r[0]
            result.setdefault(uid, []).append({"email": r[1], "password": r[2], "player_id": r[3], "name": r[4], "saved_at": r[5]})
        return result
    
    # ----- Bot Settings -----
    def get_setting(self, key: str, default: Any = None) -> Any:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            row = conn.execute("SELECT value FROM bot_settings WHERE key=?", (key,)).fetchone()
        if row:
            try:
                return json.loads(row[0])
            except:
                return row[0]
        return default
    
    def set_setting(self, key: str, value: Any):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO bot_settings (key, value) VALUES (?, ?)",
                (key, json.dumps(value) if not isinstance(value, str) else value)
            )
            conn.commit()
    
    # ----- ПРЕМИУМ-ДОСТУП (старая логика) -----
    def set_premium_access(self, user_id: int, expires_at: datetime):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO premium_access (user_id, expires_at) VALUES (?, ?)",
                (user_id, expires_at.isoformat())
            )
            conn.commit()
    
    def get_premium_access(self, user_id: int) -> Optional[datetime]:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            row = conn.execute("SELECT expires_at FROM premium_access WHERE user_id=?", (user_id,)).fetchone()
        if row:
            try:
                return datetime.fromisoformat(row[0])
            except:
                return None
        return None
    
    def has_premium_access(self, user_id: int) -> bool:
        expires = self.get_premium_access(user_id)
        if expires is None:
            return False
        return expires > datetime.now()

    # ★★★★★ НОВАЯ ЛОГИКА: КРЕДИТЫ И ПАКЕТЫ ★★★★★
    def get_user_entitlements(self, user_id: int) -> dict:
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            row = conn.execute(
                "SELECT free_attempts_json, paid_attempts, monthly_quota, monthly_expires, lifetime_unlimited, processed_payments_json FROM user_entitlements WHERE user_id=?", 
                (user_id,)
            ).fetchone()
            
        if not row:
            self.create_user_entitlements(user_id)
            return {
                "free_attempts": [], "paid_attempts": 0, "monthly_quota": 0,
                "monthly_expires": None, "lifetime_unlimited": False, "processed_payments": []
            }
        
        expires = None
        if row[3]:
            try: expires = datetime.fromisoformat(row[3])
            except: pass
            
        return {
            "free_attempts": json.loads(row[0]),
            "paid_attempts": row[1],
            "monthly_quota": row[2],
            "monthly_expires": expires,
            "lifetime_unlimited": bool(row[4]),
            "processed_payments": json.loads(row[5])
        }

    def create_user_entitlements(self, user_id: int):
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("INSERT OR IGNORE INTO user_entitlements (user_id) VALUES (?)", (user_id,))
            conn.commit()

    def update_user_entitlements(self, user_id: int, data: dict):
        expires_str = data.get("monthly_expires").isoformat() if data.get("monthly_expires") else None
        with sqlite3.connect(self.db_path, timeout=20, check_same_thread=False) as conn:
            conn.execute("""
                UPDATE user_entitlements 
                SET free_attempts_json=?, paid_attempts=?, monthly_quota=?, monthly_expires=?, lifetime_unlimited=?, processed_payments_json=?
                WHERE user_id=?
            """, (
                json.dumps(data.get("free_attempts", [])),
                data.get("paid_attempts", 0),
                data.get("monthly_quota", 0),
                expires_str,
                1 if data.get("lifetime_unlimited") else 0,
                json.dumps(data.get("processed_payments", [])),
                user_id
            ))
            conn.commit()

# Глобальный экземпляр
_storage = None

def get_storage():
    global _storage
    if _storage is None:
        _storage = Storage()
    return _storage