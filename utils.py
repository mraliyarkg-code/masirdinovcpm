#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import time
import random
import string
import asyncio
import concurrent.futures
from datetime import datetime, timedelta
from typing import Dict, Any, Tuple, Optional

from config import bot, ADMIN_IDS, ALLOWED_KEYS
from state import (
    KEY_USAGE, KEY_USAGE_COUNT, KEY_USERS_DETAILS,
    TIME_KEYS, TRIAL_KEYS, FREE_TRIAL_USERS,
    user_sessions, user_logs, saved_accounts, banned_users,
    total_users, user_cpm_version, bot_status,
    get_user_language, set_user_language
)
from localization import get_text as get_localized_text

# ------------------- ASYNC RUNNER ---------------------------
# Создаем пул потоков для запуска тяжелых асинхронных задач
_executor = concurrent.futures.ThreadPoolExecutor(max_workers=5)

def run_async(coro):
    """Запускает асинхронную функцию в отдельном потоке, чтобы не блокировать main_thread telebot"""
    def _run():
        return asyncio.run(coro)
    
    future = _executor.submit(_run)
    return future.result() # Возвращает результат в текущий поток

# ------------------- ЛОКАЛИЗАЦИЯ ---------------------------
def get_text(chat_id: int, key: str, **kwargs) -> str:
    lang = get_user_language(chat_id)
    return get_localized_text(lang, key, **kwargs)

# ------------------- ADMIN NOTIFICATION --------------------
def notify_admins(message_text, parse_mode='HTML'):
    for admin_id in ADMIN_IDS:
        try:
            bot.send_message(admin_id, f"📢 New Notification\n━━━━━━━━━━━━━━━━━━━━━\n{message_text}", parse_mode=parse_mode)
        except Exception as e:
            print(f"Failed to notify admin {admin_id}: {e}")

# ------------------- TIME KEY FUNCTIONS --------------------
def generate_time_key():
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=16))

def create_time_key(duration_hours: int, max_users: int, max_clones: int, created_by: int) -> str:
    """Admin-defined time key.

    duration_hours: how long the key stays valid for new activations.
    max_users: how many different people may activate this key.
    max_clones: how many clone credits EACH user who activates it receives
        (granted once per user, the same way a purchased package is).
    """
    key = generate_time_key()
    TIME_KEYS[key] = {
        "expires": datetime.now() + timedelta(hours=duration_hours),
        "duration": duration_hours,
        "max_users": max_users,
        "max_clones": max_clones,
        "users": [],
        "created_by": created_by,
        "created_at": datetime.now(),
        "key_type": "time"
    }
    return key

def use_time_key(key: str, user_id: int) -> Tuple[bool, str]:
    if key not in TIME_KEYS:
        return False, "Key not found"
    key_data = TIME_KEYS[key]
    if datetime.now() > key_data["expires"]:
        return False, "Key has expired"

    users = key_data.setdefault("users", [])
    max_users = key_data.get("max_users", 1)
    max_clones = key_data.get("max_clones", 0)

    if user_id in users:
        return True, "Key is still valid for you"

    if len(users) >= max_users:
        return False, "Key usage limit reached"

    users.append(user_id)
    if max_clones:
        from entitlements import add_package
        add_package(user_id, "paid_attempts", max_clones)
    return True, "Key activated successfully"

def get_time_key_info(key: str) -> Optional[Dict[str, Any]]:
    return TIME_KEYS.get(key)

# ------------------- TRIAL KEY FUNCTIONS --------------------
def generate_trial_key():
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=12))

def create_trial_key(user_id=None, minutes=10):
    key = generate_trial_key()
    TRIAL_KEYS[key] = {
        "user_id": user_id,
        "expires": datetime.now() + timedelta(minutes=minutes),
        "used": False,
        "created_at": datetime.now(),
        "duration": minutes,
        "used_at": None,
        "key_type": "trial"
    }
    return key

def use_trial_key(key, user_id):
    if key not in TRIAL_KEYS:
        return False, "invalid"
    trial_data = TRIAL_KEYS[key]
    if datetime.now() > trial_data["expires"]:
        return False, "expired"
    if trial_data["used"] and trial_data["user_id"] != user_id:
        return False, "used_by_other"
    if trial_data["used"] and trial_data["user_id"] == user_id:
        return True, "already_used_same_user"
    TRIAL_KEYS[key]["used"] = True
    TRIAL_KEYS[key]["user_id"] = user_id
    TRIAL_KEYS[key]["used_at"] = datetime.now()
    return True, "success"

def can_use_free_trial(user_id):
    if user_id not in FREE_TRIAL_USERS:
        return True, 0, 0
    last_used = FREE_TRIAL_USERS[user_id]["last_used"]
    days_passed = (datetime.now() - last_used).days
    if days_passed >= 5:
        return True, 0, 0
    next_available = last_used + timedelta(days=5)
    remaining = next_available - datetime.now()
    return False, remaining.days, remaining.seconds // 3600

def register_free_trial(user_id):
    FREE_TRIAL_USERS[user_id] = {
        "last_used": datetime.now(),
        "count": FREE_TRIAL_USERS.get(user_id, {}).get("count", 0) + 1
    }

# ------------------- FORMATTING ----------------------------
def format_account_info(chat_id: int, info: Dict[str, Any]) -> str:
    if not info.get("ok"):
        return get_text(chat_id, 'cannot_load_data')
    return f"""
📊 <b>Account Info</b>
━━━━━━━━━━━━━━━━━━━━━
👤 <b>Name:</b> <code>{info.get('name', 'Unknown')}</code>
🆔 <b>ID:</b> <code>{info.get('localID', 'Unknown')}</code>
📧 <b>Email:</b> <code>{info.get('email', 'Unknown')}</code>
💰 <b>Money:</b> <code>{info.get('money', 0):,}</code>
💎 <b>Coins:</b> <code>{info.get('coin', 0):,}</code>
━━━━━━━━━━━━━━━━━━━━━
"""

# ------------------- ACL ----------------------------
def is_admin(chat_id):
    return chat_id in ADMIN_IDS

def is_banned(chat_id):
    return chat_id in banned_users

# ------------------- LOGGING ----------------------------
def add_log(chat_id, action):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    user_logs.append(f"[{timestamp}] User {chat_id}: {action}")
    if len(user_logs) > 100:
        user_logs.pop(0)

def save_account(chat_id, email, password, player_id=None, name=None):
    if chat_id not in saved_accounts:
        saved_accounts[chat_id] = []
    account_data = {
        "email": email,
        "password": password,
        "player_id": player_id,
        "name": name,
        "saved_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    for acc in saved_accounts[chat_id]:
        if acc["email"] == email:
            acc.update(account_data)
            return
    saved_accounts[chat_id].append(account_data)

def refresh_account_data(chat_id):
    if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in'):
        return False, get_text(chat_id, 'must_login')
    
    web_uid = user_sessions[chat_id].get('web_uid')
    if not web_uid:
        return False, get_text(chat_id, 'session_expired')
    
    email = user_sessions[chat_id].get('email')
    if not email:
        return False, "No email"
    
    try:
        from state import get_nuker_instance
        nuker = get_nuker_instance()
        ck = nuker._ck(web_uid, email)
        if ck in nuker.cache:
            del nuker.cache[ck]
        success = run_async(nuker.load_account(web_uid, force=True))
        if success:
            return True, "Data refreshed successfully"
        else:
            return False, "Failed to load data from server"
    except Exception as e:
        return False, f"Error: {str(e)}"

# ------------------- ДОПОЛНИТЕЛЬНЫЕ ФУНКЦИИ -------------------
def format_number(num):
    return f"{num:,}"

def get_current_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def truncate_text(text, max_length=100):
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."

def safe_send_message(chat_id, text, parse_mode='HTML', reply_markup=None):
    try:
        return bot.send_message(chat_id, text, parse_mode=parse_mode, reply_markup=reply_markup)
    except Exception as e:
        print(f"Failed to send message to {chat_id}: {e}")
        return None

def safe_edit_message(chat_id, message_id, text, parse_mode='HTML', reply_markup=None):
    try:
        return bot.edit_message_text(text, chat_id, message_id, parse_mode=parse_mode, reply_markup=reply_markup)
    except Exception as e:
        print(f"Failed to edit message {message_id} for {chat_id}: {e}")
        return None
