#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import telebot
import urllib3
from dotenv import load_dotenv

load_dotenv()
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ============================================================
# ★★★★★ ГЛАВНЫЙ ПЕРЕКЛЮЧАТЕЛЬ ПЛАТЕЖЕЙ ★★★★★
# ============================================================
# True  → платёжная система включена (кнопки Keys / Buy Plan видны)
# False → платёжная система СКРЫТА, все функции бесплатны при подписке на группу
PAYMENTS_ENABLED = os.getenv('PAYMENTS_ENABLED', 'false').lower() == 'true'

# ------------------- BOT TOKEN & INSTANCE -------------------
BOT_TOKEN = os.getenv('BOT_TOKEN')
bot = telebot.TeleBot(BOT_TOKEN, threaded=True)

# Защита от ошибки 400 "query is too old": если нажатие кнопки устарело,
# просто игнорируем ответ, чтобы хендлер не падал и не ломал polling.
from telebot.apihelper import ApiTelegramException

_orig_answer_callback_query = bot.answer_callback_query

def _safe_answer_callback_query(*args, **kwargs):
    try:
        return _orig_answer_callback_query(*args, **kwargs)
    except ApiTelegramException as e:
        msg = str(e)
        if "query is too old" in msg or "query ID is invalid" in msg:
            return False
        raise

bot.answer_callback_query = _safe_answer_callback_query

# ------------------- ADMINS & KEYS --------------------------
ADMIN_IDS = [int(x.strip()) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip()]
ALLOWED_KEYS = ["masirdinov"]  # Базовые ключи (переносятся в БД при старте)
CHANNEL_ID = os.getenv('CHANNEL_ID')       # для уведомлений
CHANNEL_LINK = os.getenv('CHANNEL_LINK')   # для кнопки "канал"

# ============================================================
# ★★★★★ ОБЯЗАТЕЛЬНАЯ ПОДПИСКА НА ГРУППУ ★★★★★
# ============================================================
# ID группы/канала, на которую должна быть подписка (например: -1001234567890)
REQUIRED_CHAT_ID = os.getenv('REQUIRED_CHAT_ID', CHANNEL_ID)
# Публичная ссылка на группу (например: https://t.me/yourgroup)
REQUIRED_CHAT_URL = os.getenv('REQUIRED_CHAT_URL', CHANNEL_LINK)
# Название группы для отображения в сообщениях
REQUIRED_CHAT_NAME = os.getenv('REQUIRED_CHAT_NAME', 'нашу группу')

# ------------------- CPM1 API --------------------------------
FK = os.getenv('CPM1_API_KEY', '')
LOAD_URL = "https://europe-west1-cp-multiplayer.cloudfunctions.net/GetPlayerRecords3"
SAVE_URL = "https://europe-west1-cp-multiplayer.cloudfunctions.net/SavePlayerRecordsPartially8"
RANK_URL = "https://us-central1-cp-multiplayer.cloudfunctions.net/SetUserRating5"
MAX_MONEY = 50_000_000
MAX_COIN = 500_000

GAME_HEADERS = {
    "Accept": "*/*",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json",
    "User-Agent": "UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)",
    "X-Unity-Version": "2022.3.62f2",
}

# ------------------- CPM2 API --------------------------------
CPM2_API_KEY = os.getenv('CPM2_API_KEY', '')
CPM2_BASE = 'https://europe-west1-cpm-2-7cea1.cloudfunctions.net'
CPM2_OG_KEY = os.getenv('CPM2_OG_KEY', '')
CPM2_VERSION = '1.3.2.3'
CPM2_CLIENT_HASH = os.getenv('CPM2_CLIENT_HASH', '')
CPM2_BUNDLE_ID = 'com.olzhas.carparking.multyplayer2'
CPM2_OG_BASE = 'https://cpm-2.ogames.kz/api'
CPM2_KEY_ADD = os.getenv('CPM2_KEY_ADD', '')
CPM2_IV_ADD = os.getenv('CPM2_IV_ADD', '')
CPM2_USER_AGENT = 'UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)'
FB_SIGNUP_CPM2 = f'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={CPM2_API_KEY}'

# ------------------- SOURCE ACCOUNT -------------------------
SOURCE_ACCOUNT = (
    os.getenv('SOURCE_ACCOUNT_EMAIL', ''),
    os.getenv('SOURCE_ACCOUNT_PASSWORD', '')
)

# ------------------- API SERVER -----------------------------
API_SERVER_URL = os.getenv('API_SERVER_URL', 'http://localhost:8000')
API_SERVER_KEY = os.getenv('API_SERVER_KEY', '')

API_KEYS = {
    os.getenv('API_SERVER_KEY', ''): {"coins": 1000, "is_unlimited": False},
}

# ------------------- CRYPTO FLAGS ---------------------------
HAS_CRYPTO = True
HAS_BROTLI = True
