#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
import signal
import sys
import threading
import uvicorn
import requests
import logging

from config import bot
import handlers
from api_server import app

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== КОНФИГУРАЦИЯ KEEP-ALIVE ====================
# URL для пинга: Render сам задаёт RENDER_EXTERNAL_URL для каждого сервиса,
# поэтому каждая копия пингует именно себя, а не чужой сервис.
# Можно переопределить вручную через env SELF_URL.
SELF_URL = (os.getenv("SELF_URL") or os.getenv("RENDER_EXTERNAL_URL") or "http://localhost:8000").rstrip("/")
PING_INTERVAL = 280  # Пинговать каждые 5 минут (300 секунд)
KEEP_ALIVE_ENABLED = True  # Включить/выключить keep-alive

# ==================== ПРОВЕРКА API СЕРВЕРА ====================
def wait_for_api(max_attempts=10, delay=2):
    """Ждём, пока API сервер запустится"""
    logger.info("⏳ Waiting for API server to start...")
    for i in range(max_attempts):
        try:
            response = requests.get("http://localhost:8000/health", timeout=2)
            if response.status_code == 200:
                logger.info("✅ API Server is ready!")
                return True
        except:
            pass
        logger.info(f"   Attempt {i+1}/{max_attempts}...")
        time.sleep(delay)
    logger.warning("⚠️ API Server did not start in time!")
    return False

def run_api_server():
    """Запуск FastAPI сервера"""
    logger.info("📡 Starting API Server on http://0.0.0.0:8000")
    try:
        uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")
    except Exception as e:
        logger.error(f"❌ API Server error: {e}")

# ==================== KEEP-ALIVE ФУНКЦИЯ ====================
def keep_alive_ping():
    """
    Пингует собственный сервер, чтобы предотвратить засыпание.
    Работает для Render, Railway, Heroku и других платформ.
    """
    if not KEEP_ALIVE_ENABLED:
        logger.info("Keep-alive is disabled")
        return
    
    logger.info(f"🔄 Keep-alive started (ping every {PING_INTERVAL} seconds)")
    
    while True:
        try:
            # Пинуем собственный API сервер
            response = requests.get(f"{SELF_URL}/health", timeout=10)
            logger.info(f"💓 Self-ping: {response.status_code}")
            
            # Также пинуем корневой URL
            response2 = requests.get(SELF_URL, timeout=10)
            logger.info(f"💓 Root ping: {response2.status_code}")
            
        except Exception as e:
            logger.warning(f"⚠️ Self-ping failed: {e}")
        
        # Ждём перед следующим пином
        time.sleep(PING_INTERVAL)

# ==================== ДОПОЛНИТЕЛЬНЫЙ ВНЕШНИЙ ПИНГ ====================
def external_ping():
    """
    Пингует внешние сервисы для поддержания активности.
    Можно добавить UptimeRobot или подобные сервисы.
    """
    external_urls = [
        # Добавьте сюда URL вашего бота
        # "https://your-app-name.onrender.com",
    ]
    
    if not external_urls:
        return
    
    while True:
        for url in external_urls:
            try:
                response = requests.get(url, timeout=10)
                logger.info(f"💓 External ping to {url}: {response.status_code}")
            except Exception as e:
                logger.warning(f"⚠️ External ping failed: {e}")
        
        time.sleep(PING_INTERVAL * 2)

# ==================== ОБРАБОТКА СИГНАЛОВ ====================
def signal_handler(sig, frame):
    logger.info("\n🛑 Stopping...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# ==================== ГЛАВНАЯ ФУНКЦИЯ ====================
if __name__ == "__main__":
    print("="*60)
    print("EPSTAIN BOT + API SERVER")
    print("="*60)
    
    # Запускаем API сервер в отдельном потоке
    api_thread = threading.Thread(target=run_api_server, daemon=True)
    api_thread.start()
    
    # Ждём запуска API сервера
    api_ready = wait_for_api(max_attempts=15, delay=2)
    
    if not api_ready:
        logger.warning("⚠️ Continuing anyway... (API may not work)")
    
    # Запускаем keep-alive пинг в отдельном потоке
    keep_alive_thread = threading.Thread(target=keep_alive_ping, daemon=True)
    keep_alive_thread.start()
    
    # Запускаем внешний пинг (если настроен)
    external_ping_thread = threading.Thread(target=external_ping, daemon=True)
    external_ping_thread.start()
    
    logger.info("🤖 Starting bot...")
    print("="*60)
    print("Press Ctrl+C to stop")
    
    try:
        # skip_pending: не обрабатывать накопившиеся за время простоя апдейты
        # (старые нажатия кнопок вызывали ошибку 400 "query is too old")
        bot.infinity_polling(timeout=20, long_polling_timeout=20, skip_pending=True)
    except KeyboardInterrupt:
        logger.info("\n🛑 Stopped by user")
    except Exception as e:
        logger.error(f"❌ Bot crashed: {e}")
        time.sleep(5)