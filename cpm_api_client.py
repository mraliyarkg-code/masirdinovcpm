#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Клиент для подключения к твоему API серверу (cpm_api_server)
"""

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json
from typing import Dict, Any, Optional, Tuple

from config import API_SERVER_URL, API_SERVER_KEY

class CPMAPIClient:
    """Клиент для работы с API сервером"""
    
    def __init__(self, access_key: str = None, api_url: str = None):
        self.access_key = access_key or API_SERVER_KEY
        self.api_url = api_url or API_SERVER_URL  # ← БЕРЁТ ИЗ CONFIG
        self.auth_token = None
        self.firebase_uid = None
    
    def _request(self, endpoint: str, data: Dict[str, Any] = None, method: str = "POST") -> Dict[str, Any]:
        """Базовый запрос к API"""
        params = {"key": self.access_key}
        
        if self.auth_token and endpoint not in ["account_login", "account_register"]:
            if data is None:
                data = {}
            data["account_auth"] = self.auth_token
        
        headers = {"Content-Type": "application/json"}
        
        try:
            if method.upper() == "GET":
                response = requests.get(
                    f"{self.api_url}/{endpoint}",
                    params=params,
                    headers=headers,
                    timeout=30
                )
            else:
                response = requests.post(
                    f"{self.api_url}/{endpoint}",
                    params=params,
                    json=data or {},
                    headers=headers,
                    timeout=30
                )
            
            print(f"[DEBUG] {endpoint} - Status: {response.status_code}")
            print(f"[DEBUG] Response: {response.text[:200]}")
            
            return response.json()
        except Exception as e:
            return {"ok": False, "error": str(e)}
    
    def register(self, email: str, password: str) -> Tuple[bool, str]:
        """Регистрация нового аккаунта"""
        result = self._request("account_register", {
            "account_email": email,
            "account_password": password
        })
        
        if result.get("ok"):
            self.auth_token = result.get("auth")
            self.firebase_uid = result.get("firebase_uid")
            return True, "Account created successfully!"
        else:
            error_code = result.get("error", 1)
            error_messages = {
                105: "Email already exists",
                106: "Password too weak (min 6 characters)",
                103: "Invalid access key",
                104: "Registration failed"
            }
            return False, error_messages.get(error_code, f"Unknown error: {error_code}")
    
    # ==================== ЭКОНОМИКА ====================
    
    def set_player_money(self, amount: int) -> Dict[str, Any]:
        """Установка денег"""
        result = self._request("set_money", {"amount": amount}, method="POST")
        return result
    
    def set_player_coins(self, amount: int) -> Dict[str, Any]:
        """Установка монет"""
        result = self._request("set_coins", {"amount": amount}, method="POST")
        return result
    
    def set_player_rank(self) -> Dict[str, Any]:
        """Установка King Rank"""
        result = self._request("set_rank", data={}, method="POST")
        return result
    
    # ==================== ПРОФИЛЬ ====================
    
    def set_player_name(self, name: str) -> Dict[str, Any]:
        """Смена имени"""
        result = self._request("set_name", {"name": name}, method="POST")
        return result
    
    def set_player_localid(self, new_id: str) -> Dict[str, Any]:
        """Смена ID"""
        result = self._request("set_id", {"id": new_id}, method="POST")
        return result
    
    def delete_friends(self) -> Dict[str, Any]:
        """Удаление друзей"""
        result = self._request("delete_friends", data={}, method="POST")
        return result
    
    # ==================== РАЗБЛОКИРОВКИ ====================
    
    def unlock_w16(self) -> Dict[str, Any]:
        """Разблокировка W16 Engine"""
        result = self._request("unlock_w16", data={}, method="POST")
        return result
    
    def unlock_horns(self) -> Dict[str, Any]:
        """Разблокировка Horns"""
        result = self._request("unlock_horns", data={}, method="POST")
        return result
    
    def disable_damage(self) -> Dict[str, Any]:
        """Отключение повреждений"""
        result = self._request("disable_damage", data={}, method="POST")
        return result
    
    def unlimited_fuel(self) -> Dict[str, Any]:
        """Бесконечное топливо"""
        result = self._request("unlimited_fuel", data={}, method="POST")
        return result
    
    def unlock_smoke(self) -> Dict[str, Any]:
        """Разблокировка Smoke"""
        result = self._request("unlock_smoke", data={}, method="POST")
        return result
    
    def unlock_animations(self) -> Dict[str, Any]:
        """Разблокировка анимаций"""
        result = self._request("unlock_animations", data={}, method="POST")
        return result
    
    def unlock_wheels(self) -> Dict[str, Any]:
        """Разблокировка колёс"""
        result = self._request("unlock_wheels", data={}, method="POST")
        return result
    
    def unlock_houses(self) -> Dict[str, Any]:
        """Разблокировка домов"""
        result = self._request("unlock_houses", data={}, method="POST")
        return result
    
    def unlock_equipments_male(self) -> Dict[str, Any]:
        """Разблокировка мужской одежды"""
        result = self._request("unlock_equipments_male", data={}, method="POST")
        return result
    
    def unlock_equipments_female(self) -> Dict[str, Any]:
        """Разблокировка женской одежды"""
        result = self._request("unlock_equipments_female", data={}, method="POST")
        return result
    
    # ==================== МАШИНЫ ====================
    
    def unlock_all_cars(self) -> Dict[str, Any]:
        """Разблокировка всех машин"""
        result = self._request("unlock_all_cars", data={}, method="POST")
        return result
    
    def unlock_paid_cars(self) -> Dict[str, Any]:
        """Разблокировка платных машин"""
        result = self._request("unlock_paid_cars", data={}, method="POST")
        return result
    
    def unlock_cars_siren(self) -> Dict[str, Any]:
        """Разблокировка сирен"""
        result = self._request("unlock_cars_siren", data={}, method="POST")
        return result
    
    def clone_account(self, to_email: str, to_password: str) -> Dict[str, Any]:
        """Клонирование аккаунта"""
        result = self._request("clone", {
            "account_email": to_email,
            "account_password": to_password
        }, method="POST")
        return result