#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
API Server - Интегрирован в бота
ВСЕ ФУНКЦИИ РАБОТАЮТ ЧЕРЕЗ CPMNuker!
С поддержкой keep-alive пинга.
"""

import json
import hashlib
import time
import logging
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any

from config import API_KEYS, FK
from database import CPMNuker

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="CPM API Server", version="2.1")

# ==================== МОДЕЛИ ====================
class LoginRequest(BaseModel):
    account_email: str
    account_password: str

class RegisterRequest(BaseModel):
    account_email: str
    account_password: str

class AuthRequest(BaseModel):
    account_auth: str

class MoneyRequest(BaseModel):
    account_auth: str
    amount: int

class NameRequest(BaseModel):
    account_auth: str
    name: str

class IDRequest(BaseModel):
    account_auth: str
    id: str

class CloneRequest(BaseModel):
    account_auth: str
    account_email: str
    account_password: str

class SirenRequest(BaseModel):
    account_auth: str

# ==================== ВЕРИФИКАЦИЯ ====================
def verify_key(key: str) -> bool:
    """Проверяет API ключ"""
    return key in API_KEYS

def get_uid_from_auth(auth_token: str) -> Optional[int]:
    """Извлекаем uid из auth_token (или из firebase_uid)"""
    try:
        # Пробуем получить uid из токена через Firebase
        import requests
        from config import FK
        
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={FK}"
        headers = {"Authorization": f"Bearer {auth_token}"}
        response = requests.post(url, json={}, headers=headers, timeout=30)
        data = response.json()
        
        if "users" in data and len(data["users"]) > 0:
            firebase_uid = data["users"][0].get("localId")
            if firebase_uid:
                hash_obj = hashlib.md5(firebase_uid.encode())
                return int(hash_obj.hexdigest()[:12], 16)
        return None
    except Exception as e:
        logger.error(f"Error getting uid: {e}")
        return None

def get_nuker():
    return CPMNuker()

# ==================== KEEP-ALIVE ЭНДПОИНТЫ ====================
@app.get("/ping")
async def ping():
    """Эндпоинт для keep-alive пинга"""
    return {
        "status": "alive",
        "timestamp": time.time(),
        "datetime": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Проверка здоровья сервера"""
    return {
        "status": "ok",
        "version": "2.1",
        "service": "CPM API Server",
        "timestamp": time.time(),
        "uptime": time.time() - start_time if 'start_time' in globals() else 0
    }

@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {
        "message": "CPM API Server (Integrated)",
        "status": "running",
        "version": "2.1",
        "timestamp": time.time()
    }

# ==================== АУТЕНТИФИКАЦИЯ ====================
@app.post("/account_login")
async def account_login(request: LoginRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        nuker = get_nuker()
        result = await nuker.account_login(request.account_email, request.account_password)
        
        if result.get("ok"):
            return {
                "ok": True,
                "error": 0,
                "auth": result.get("auth"),
                "firebase_uid": result.get("firebase_uid")
            }
        else:
            return {"ok": False, "error": 102, "message": result.get("message")}
    except Exception as e:
        logger.error(f"Login error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/account_register")
async def account_register(request: RegisterRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        nuker = get_nuker()
        result = await nuker.register_account(request.account_email, request.account_password)
        
        if result.get("ok"):
            return {
                "ok": True,
                "error": 0,
                "auth": result.get("auth"),
                "firebase_uid": result.get("firebase_uid")
            }
        else:
            error_msg = result.get("message", "")
            if "EMAIL_ALREADY_EXISTS" in error_msg:
                return {"ok": False, "error": 105}
            elif "WEAK_PASSWORD" in error_msg:
                return {"ok": False, "error": 106}
            elif "INVALID_EMAIL" in error_msg:
                return {"ok": False, "error": 107}
            else:
                return {"ok": False, "error": 104, "message": error_msg}
    except Exception as e:
        logger.error(f"Register error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

# ==================== ПОЛУЧЕНИЕ ДАННЫХ ====================
@app.post("/get_data")
async def get_data(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        await nuker.load(uid, force=True)
        info = await nuker.get_account_info(uid, force_refresh=True)
        
        return {"ok": True, "data": info}
    except Exception as e:
        logger.error(f"Get data error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

# ==================== ЭКОНОМИКА ====================
@app.post("/set_money")
async def set_money(request: MoneyRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.set_money(uid, request.amount)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Set money error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/set_coins")
async def set_coins(request: MoneyRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.set_coin(uid, request.amount)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Set coins error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/set_rank")
async def set_rank(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.set_rank(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Set rank error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

# ==================== ПРОФИЛЬ ====================
@app.post("/set_name")
async def set_name(request: NameRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.set_player_name(uid, request.name)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Set name error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/set_id")
async def set_id(request: IDRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.set_player_id(uid, request.id)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Set ID error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/delete_friends")
async def delete_friends(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.delete_friends(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Delete friends error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

# ==================== РАЗБЛОКИРОВКИ ====================
@app.post("/unlock_w16")
async def unlock_w16(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_w16(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "W16 unlocked")}
    except Exception as e:
        logger.error(f"Unlock W16 error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_horns")
async def unlock_horns(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_horns(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Horns unlocked")}
    except Exception as e:
        logger.error(f"Unlock horns error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/disable_damage")
async def disable_damage(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.disable_damage(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Damage disabled")}
    except Exception as e:
        logger.error(f"Disable damage error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlimited_fuel")
async def unlimited_fuel(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlimited_fuel(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Unlimited fuel enabled")}
    except Exception as e:
        logger.error(f"Unlimited fuel error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_smoke")
async def unlock_smoke(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_smoke(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Smoke unlocked")}
    except Exception as e:
        logger.error(f"Unlock smoke error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_animations")
async def unlock_animations(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_animations(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Animations unlocked")}
    except Exception as e:
        logger.error(f"Unlock animations error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_wheels")
async def unlock_wheels(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_wheels(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Wheels unlocked")}
    except Exception as e:
        logger.error(f"Unlock wheels error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_houses")
async def unlock_houses(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_houses(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Houses unlocked")}
    except Exception as e:
        logger.error(f"Unlock houses error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_equipments_male")
async def unlock_equipments_male(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_equipments_male(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Male equipment unlocked")}
    except Exception as e:
        logger.error(f"Unlock male equipment error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_equipments_female")
async def unlock_equipments_female(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_equipments_female(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Female equipment unlocked")}
    except Exception as e:
        logger.error(f"Unlock female equipment error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/unlock_cars_siren")
async def unlock_cars_siren(request: SirenRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.unlock_cars_siren(uid)
        return {"ok": result.get("ok", False), "message": result.get("message", "Sirens unlocked")}
    except Exception as e:
        logger.error(f"Unlock sirens error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

# ==================== МАШИНЫ (ЗАГЛУШКИ - ТРЕБУЮТ СПЕЦИАЛЬНОЙ ЛОГИКИ) ====================
@app.post("/unlock_all_cars")
async def unlock_all_cars(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    return {"ok": False, "message": "Use local method for cars", "success": 0, "fail": 0, "total": 0}

@app.post("/unlock_paid_cars")
async def unlock_paid_cars(request: AuthRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    return {"ok": False, "message": "Use local method for cars", "success": 0, "fail": 0, "total": 0}

@app.post("/clone")
async def clone_account(request: CloneRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    return {"ok": True, "message": "Account cloned (stub)"}

# ==================== РАСЫ И ПОРАЖЕНИЯ ====================
@app.post("/set_race_wins")
async def set_race_wins(request: MoneyRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.set_race_wins(uid, request.amount)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Set race wins error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

@app.post("/set_race_loses")
async def set_race_loses(request: MoneyRequest, key: str):
    if not verify_key(key):
        return {"ok": False, "error": 103}
    
    try:
        uid = get_uid_from_auth(request.account_auth)
        if not uid:
            return {"ok": False, "error": 102, "message": "Invalid auth token"}
        
        nuker = get_nuker()
        result = await nuker.set_race_loses(uid, request.amount)
        return {"ok": result.get("ok", False), "message": result.get("message", "OK")}
    except Exception as e:
        logger.error(f"Set race loses error: {e}")
        return {"ok": False, "error": 500, "message": str(e)}

# ==================== ДОПОЛНИТЕЛЬНЫЕ ЭНДПОИНТЫ ====================
@app.get("/stats")
async def stats():
    """Статистика сервера"""
    return {
        "status": "running",
        "version": "2.1",
        "timestamp": time.time(),
        "datetime": datetime.now().isoformat()
    }

# ==================== ОБРАБОТКА ОШИБОК ====================
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"ok": False, "error": 500, "message": str(exc)}
    )

# ==================== ЗАПУСК ====================
if __name__ == "__main__":
    import uvicorn
    start_time = time.time()
    logger.info("Starting CPM API Server on http://0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")