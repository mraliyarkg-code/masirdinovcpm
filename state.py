#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Global state variables – с постоянным хранением в SQLite.
Все данные автоматически сохраняются и загружаются при старте.
Теперь поддерживаются:
- обычные ключи (ALLOWED_KEYS)
- временные ключи (TIME_KEYS)
- пробные ключи (TRIAL_KEYS)
- премиум-доступ (premium_access)
- сессии пользователей (user_sessions)
- FREE_TRIAL_USERS (для бесплатных попыток)
- Языки пользователей (user_languages)
"""

from typing import Dict, List, Set, Any, Optional, Tuple
from datetime import datetime, timedelta
from storage import get_storage

# ------------------- ИНИЦИАЛИЗАЦИЯ ХРАНИЛИЩА -----------------
storage = get_storage()

# ------------------- ЗАГРУЗКА ДАННЫХ ИЗ БД ------------------
def load_state():
    """Загружает все данные из БД в глобальные переменные."""
    global ALLOWED_KEYS, TIME_KEYS, TRIAL_KEYS, KEY_USAGE, KEY_USAGE_COUNT, KEY_USERS_DETAILS
    global user_sessions, user_states, banned_users, user_logs, total_users, saved_accounts
    global user_cpm_version, bot_status, FREE_ATTEMPT_USED, FREE_TRIAL_USERS, user_languages

    # ---- КЛЮЧИ ----
    all_keys = storage.get_all_keys()
    ALLOWED_KEYS = []
    TIME_KEYS = {}
    TRIAL_KEYS = {}
    for k in all_keys:
        key = k['key']
        ktype = k['key_type']
        if ktype == 'normal':
            ALLOWED_KEYS.append(key)
        elif ktype == 'time':
            data = {k: v for k, v in k.items() if k not in ('key', 'key_type')}
            if 'expires' in data and isinstance(data['expires'], str):
                try:
                    data['expires'] = datetime.fromisoformat(data['expires'])
                except:
                    pass
            TIME_KEYS[key] = data
        elif ktype == 'trial':
            data = {k: v for k, v in k.items() if k not in ('key', 'key_type')}
            if 'expires' in data and isinstance(data['expires'], str):
                try:
                    data['expires'] = datetime.fromisoformat(data['expires'])
                except:
                    pass
            TRIAL_KEYS[key] = data

    # ---- ИСПОЛЬЗОВАНИЕ КЛЮЧЕЙ ----
    KEY_USAGE = storage.get_all_key_usage()
    KEY_USAGE_COUNT = {key: len(users) for key, users in KEY_USAGE.items()}
    KEY_USERS_DETAILS = {}

    # ---- СЕССИИ ----
    user_sessions = storage.get_all_sessions()

    # ---- FREE ATTEMPTS ----
    FREE_ATTEMPT_USED = {uid: True for uid in storage.get_all_free_attempts()}

    # ---- FREE TRIAL USERS (для совместимости с utils.py) ----
    FREE_TRIAL_USERS = {}

    # ---- ПОЛЬЗОВАТЕЛИ ----
    total_users = set(storage.get_total_users())

    # ---- БАНЫ ----
    banned_users = set(storage.get_banned_users())

    # ---- СОХРАНЁННЫЕ АККАУНТЫ ----
    saved_accounts = storage.get_all_saved_accounts()

    # ---- ЛОГИ (последние 100) ----
    logs_data = storage.get_logs(100)
    user_logs = [f"[{log['timestamp']}] User {log['user_id']}: {log['action']}" for log in logs_data]

    # ---- СТАТУС БОТА ----
    bot_status = storage.get_setting('bot_status', True)

    # ---- ВРЕМЕННЫЕ СОСТОЯНИЯ ----
    user_states = {}
    user_cpm_version = {}
    
    # ---- ЯЗЫКИ ПОЛЬЗОВАТЕЛЕЙ ----
    user_languages = {}
    for uid in total_users:
        lang = storage.get_setting(f'lang_{uid}', None)
        if lang:
            user_languages[uid] = lang

# ------------------- СОХРАНЕНИЕ ДАННЫХ В БД ------------------
def save_state():
    """Сохраняет текущие данные в БД (вызывается при завершении или периодически)."""
    for uid, data in user_sessions.items():
        storage.set_session(uid, data)
    storage.set_setting('bot_status', bot_status)
    
    # Сохраняем языки
    for uid, lang in user_languages.items():
        storage.set_setting(f'lang_{uid}', lang)

# ------------------- ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ -------------------
ALLOWED_KEYS: List[str] = []
TIME_KEYS: Dict[str, Dict[str, Any]] = {}
TRIAL_KEYS: Dict[str, Dict[str, Any]] = {}
KEY_USAGE: Dict[str, List[int]] = {}
KEY_USAGE_COUNT: Dict[str, int] = {}
KEY_USERS_DETAILS: Dict[str, Dict[int, Dict[str, Any]]] = {}

user_sessions: Dict[int, Dict[str, Any]] = {}
user_states: Dict[int, Dict[str, Any]] = {}
banned_users: Set[int] = set()
user_logs: List[str] = []
total_users: Set[int] = set()
saved_accounts: Dict[int, List[Dict[str, Any]]] = {}
user_cpm_version: Dict[int, str] = {}
user_languages: Dict[int, str] = {}  # user_id -> 'ru' or 'en'

bot_status = True
FREE_ATTEMPT_USED: Dict[int, bool] = {}
FREE_TRIAL_USERS: Dict[int, Dict[str, Any]] = {}

# ------------------- CPMNUKER INSTANCE ----------------------
_nuker_instance = None

def get_nuker_instance():
    global _nuker_instance
    if _nuker_instance is None:
        from database import CPMNuker
        _nuker_instance = CPMNuker()
    return _nuker_instance

# ------------------- ФУНКЦИИ ДЛЯ РАБОТЫ С ДАННЫМИ ----------
def get_session(user_id: int) -> Optional[Dict[str, Any]]:
    return storage.get_session(user_id) or {}

def set_session(user_id: int, data: Dict[str, Any]):
    storage.set_session(user_id, data)
    user_sessions[user_id] = data

def delete_session(user_id: int):
    storage.delete_session(user_id)
    user_sessions.pop(user_id, None)

# ==================== РАБОТА С ЯЗЫКАМИ ====================
def get_user_language(user_id: int) -> str:
    """Получить язык пользователя"""
    return user_languages.get(user_id, 'en')  # По умолчанию английский

def set_user_language(user_id: int, lang: str):
    """Установить язык пользователя"""
    if lang not in ('ru', 'en'):
        lang = 'en'
    user_languages[user_id] = lang
    # Сохраняем в БД
    storage.set_setting(f'lang_{user_id}', lang)
    print(f"Language set for {user_id}: {lang}")  # Для отладки

def load_languages():
    """Загрузить языки из БД"""
    global user_languages
    user_languages = {}
    for uid in storage.get_total_users():
        lang = storage.get_setting(f'lang_{uid}', None)
        if lang:
            user_languages[uid] = lang

# ==================== РАБОТА С КЛЮЧАМИ (ПОСТОЯННОЕ ХРАНЕНИЕ) ====================
def add_key(key: str, key_type: str, data: Dict[str, Any]):
    """
    Добавляет ключ в БД и обновляет глобальные переменные.
    key_type: 'normal', 'time', 'trial'
    data: словарь с параметрами (expires, duration, user_id, used, etc.)
    """
    global ALLOWED_KEYS, TIME_KEYS, TRIAL_KEYS
    
    storage.save_key(key, key_type, data)
    
    if key_type == 'normal':
        if key not in ALLOWED_KEYS:
            ALLOWED_KEYS.append(key)
    elif key_type == 'time':
        TIME_KEYS[key] = data
    elif key_type == 'trial':
        TRIAL_KEYS[key] = data

def delete_key(key: str):
    """Удаляет ключ из БД и из глобальных переменных."""
    global ALLOWED_KEYS, TIME_KEYS, TRIAL_KEYS
    
    storage.delete_key(key)
    if key in ALLOWED_KEYS:
        ALLOWED_KEYS.remove(key)
    TIME_KEYS.pop(key, None)
    TRIAL_KEYS.pop(key, None)

def add_key_usage(key: str, user_id: int):
    storage.add_key_usage(key, user_id)
    KEY_USAGE.setdefault(key, []).append(user_id)
    KEY_USAGE_COUNT[key] = len(KEY_USAGE[key])

def use_free_attempt(user_id: int):
    storage.use_free_attempt(user_id)
    FREE_ATTEMPT_USED[user_id] = True

def has_free_attempt(user_id: int) -> bool:
    return storage.has_free_attempt(user_id)

def add_log(user_id: int, action: str):
    storage.add_log(user_id, action)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user_logs.append(f"[{timestamp}] User {user_id}: {action}")
    if len(user_logs) > 100:
        user_logs.pop(0)

def save_account(user_id: int, email: str, password: str, player_id: str = None, name: str = None):
    storage.save_account(user_id, email, password, player_id, name)
    saved_accounts.setdefault(user_id, []).append({
        "email": email,
        "password": password,
        "player_id": player_id,
        "name": name,
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

def add_total_user(user_id: int):
    storage.add_total_user(user_id)
    total_users.add(user_id)

def ban_user(user_id: int):
    storage.ban_user(user_id)
    banned_users.add(user_id)

def unban_user(user_id: int):
    storage.unban_user(user_id)
    banned_users.discard(user_id)

def get_logs(limit: int = 100) -> List[Dict[str, Any]]:
    return storage.get_logs(limit)

# ==================== ПРЕМИУМ-ДОСТУП ====================
def set_premium(user_id: int, expires_at: datetime):
    storage.set_premium_access(user_id, expires_at)

def get_premium_expiry(user_id: int) -> Optional[datetime]:
    return storage.get_premium_access(user_id)

def has_premium(user_id: int) -> bool:
    return storage.has_premium_access(user_id)

# ==================== FREE TRIAL ====================
def register_free_trial(user_id: int):
    """Регистрирует использование бесплатной попытки"""
    global FREE_TRIAL_USERS
    if user_id not in FREE_TRIAL_USERS:
        FREE_TRIAL_USERS[user_id] = {"count": 1, "last_used": datetime.now()}
    else:
        FREE_TRIAL_USERS[user_id]["count"] += 1
        FREE_TRIAL_USERS[user_id]["last_used"] = datetime.now()

def can_use_free_trial(user_id: int) -> Tuple[bool, int, int]:
    """Проверяет, может ли пользователь использовать бесплатную попытку"""
    if user_id not in FREE_TRIAL_USERS:
        return True, 0, 0
    last_used = FREE_TRIAL_USERS[user_id].get("last_used")
    if not last_used:
        return True, 0, 0
    days_passed = (datetime.now() - last_used).days
    if days_passed >= 5:
        return True, 0, 0
    next_available = last_used + timedelta(days=5)
    remaining = next_available - datetime.now()
    return False, remaining.days, remaining.seconds // 3600

# ==================== ЗАГРУЗКА ПРИ СТАРТЕ ====================
load_state()

# Если после загрузки ALLOWED_KEYS пуст, добавляем ключи из config.py
if not ALLOWED_KEYS:
    try:
        from config import ALLOWED_KEYS as DEFAULT_KEYS
        for k in DEFAULT_KEYS:
            add_key(k, 'normal', {})
    except ImportError:
        pass