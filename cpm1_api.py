#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
CPM1 API functions for cloning, car injection, and car unlocking.
Исправленная версия: единый SOURCE_ACCOUNT из config, рабочая функция поиска слота.
Добавлен импорт FK для корректной аутентификации.
"""

import requests
import json
import time
import random
from typing import Tuple, Optional, Dict, Any, List

# Импортируем единый источник машин и Firebase ключ из config
from config import SOURCE_ACCOUNT, FK

# ==================== СПИСОК СУЩЕСТВУЮЩИХ МАШИН В ИГРЕ (не используется для фильтрации) ====================
EXISTING_CAR_IDS = [
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 19, 20, 21, 22, 23, 24,
    27, 28, 29, 30, 31, 32, 35, 37, 39, 40, 41, 42, 43, 45, 47, 48, 49, 51, 53, 54,
    55, 56, 57, 58, 59, 60, 61, 62, 66, 70, 74, 76, 77, 81, 82, 85, 86, 87, 88, 89,
    99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114,
    115, 116, 117, 118, 120, 121, 123, 124, 126, 127, 128, 129, 130, 131, 132, 133,
    134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149,
    150, 151, 152, 153, 154, 155, 156, 157, 158, 160, 161, 162, 163, 164, 165, 166,
    167, 168, 169, 170, 171, 172, 173, 175, 176, 177, 178, 179, 180, 181, 182, 183,
    184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199,
    200, 201, 202, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216,
    217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229
]

# ==================== VERIFY USER ====================
def verify_user(email, password, max_attempts=3):
    """Верификация пользователя с повторными попытками"""
    payload = {"email": email, "password": password, "returnSecureToken": True, "clientType": "CLIENT_TYPE_ANDROID"}

    for attempt in range(max_attempts):
        try:
            response = requests.post(
                "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
                json=payload,
                params={"key": FK},  # <-- ИСПРАВЛЕНО: используется FK из config
                timeout=30
            )
            if response.status_code == 200:
                d = response.json()
                return d.get("idToken"), d.get("localId")

            if response.status_code == 400:
                error = response.json().get("error", {}).get("message", "")
                if "TOO_MANY_ATTEMPTS" in error:
                    time.sleep(2)
                    continue
                if "EMAIL_NOT_FOUND" in error or "INVALID_PASSWORD" in error:
                    return None, None
        except Exception as e:
            print(f"Login attempt {attempt+1} failed: {e}")
            time.sleep(1)

    return None, None

# ==================== CPM1 API CALL ====================
def cpm1_api(token, endpoint, data=None):
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
    try:
        response = requests.post(
            f"https://europe-west1-cp-multiplayer.cloudfunctions.net/{endpoint}",
            json={"data": data},
            headers=headers,
            timeout=30
        )
        return response.status_code, response.text
    except requests.exceptions.Timeout:
        print(f"Timeout on {endpoint}")
        return 500, json.dumps({"result": "timeout"})
    except Exception as e:
        print(f"Error on {endpoint}: {e}")
        return 500, json.dumps({"result": "error"})

# ==================== GET CARS ====================
def cpm1_get_cars(token):
    status, text = cpm1_api(token, "GetAllCars2", None)
    if status != 200:
        return None
    try:
        result = json.loads(json.loads(text)["result"])
        return result if isinstance(result, list) else None
    except:
        return None

# ==================== GET CAR IDS FROM TARGET ====================
def get_existing_car_ids(auth_token):
    """Получить список ID машин, уже существующих в целевом аккаунте"""
    cars = cpm1_get_cars(auth_token)
    if not cars:
        return []
    return [car.get('CarID', 0) for car in cars if isinstance(car, dict) and car.get('CarID', 0) >= 0]

# ==================== GET GARAGE SLOT (исправлена) ====================
def cpm1_get_garage_slot(token, max_attempts=5):
    """Поиск свободного слота в гараже (возвращает первый слот, если нет свободного)."""
    for attempt in range(max_attempts):
        try:
            status, text = cpm1_api(token, "WSGetCarListV3", 20)
            if status == 200:
                try:
                    data = json.loads(text)
                    result = json.loads(data['result'])
                    if result and isinstance(result, list) and len(result) > 0:
                        for slot in result:
                            car_id = slot.get('carID', slot.get('CarID', -1))
                            if car_id == 0:
                                return slot
                        # Если нет свободных, возвращаем первый слот (так работало раньше)
                        return result[0]
                except:
                    pass
        except:
            pass
        time.sleep(0.5)
    return None

# ==================== CLONE CAR (не используется в основном) ====================
def cpm1_clone_car(token_target, car_data, target_uid):
    """Клонирование одной машины в целевой аккаунт (чистая копия)"""
    cid = car_data.get('CarID', 0)

    car = {
        "CarID": cid,
        "Name": car_data.get('Name', f"Car_{cid}"),
        "police": False,
        "engineID": 0,
        "cdi": False,
        "isLocked": False,
        "torque": 1000.0,
        "brake": 1000.0,
        "mass": 1000.0,
        "texts": ["", "", f"{target_uid[:8].upper()}_{cid}_HZ"],
        "Vynils": {},
        "Colour": {"r": 0.5, "g": 0.5, "b": 0.5},
        "Wheels": {"id": 0, "colour": {"r": 0.5, "g": 0.5, "b": 0.5}},
        "isNew": True,
        "price": 0,
        "lock": False
    }

    slot = cpm1_get_garage_slot(token_target)
    if not slot:
        return False

    payload = {
        "ownerID": slot.get('ownerID', ''),
        "ownerName": slot.get('ownerName', ''),
        "description": slot.get('description', ''),
        "CarID": slot.get('carID', 0),
        "carGeneratedID": slot.get('carGeneratedID', ''),
        "ownerAccountID": slot.get('ownerAccountID', ''),
        "oneCar": car,
        "vynilOneCar": {},
        "loadedLocalCar": {"instanceID": random.randint(-999999, -100000)},
        "price": slot.get('price', 100),
        "SellingCar": {},
        "willReject": False,
        "dislike": 1,
        "like": 0,
        "liked": False,
        "disliked": False,
        "mode": 1,
    }

    status, text = cpm1_api(token_target, "WSPurchaseCarV3", json.dumps(payload))
    try:
        if status == 200 and json.loads(text).get('result') == 1:
            return True
        return False
    except:
        return False

# ==================== CLONE ACCOUNT (используется) ====================
def cpm1_clone_account(source_email, source_pass, target_email, target_pass):
    source_token, source_uid = verify_user(source_email, source_pass)
    if not source_token:
        return False, {"error": "Failed to login to source", "total": 0, "success": 0, "fail": 0}
    cars = cpm1_get_cars(source_token)
    if not cars or len(cars) == 0:
        return False, {"error": "Source account has no cars", "total": 0, "success": 0, "fail": 0}
    total_cars = len(cars)
    target_token, target_uid = verify_user(target_email, target_pass)
    if not target_token:
        return False, {"error": "Failed to login to target", "total": 0, "success": 0, "fail": 0}
    success_count = 0
    fail_count = 0
    for car in cars:
        if not isinstance(car, dict):
            continue
        if cpm1_clone_car(target_token, car, target_uid):
            success_count += 1
        else:
            fail_count += 1
        time.sleep(0.5)
    result_data = {"total": total_cars, "success": success_count, "fail": fail_count}
    if success_count == total_cars:
        return True, result_data
    elif success_count > 0:
        return "partial", result_data
    else:
        return False, result_data

# ==================== INJECT CAR (использует SOURCE_ACCOUNT из config) ====================
def cpm1_inject_car(email, password, car_id):
    """
    Инжект машины с проверкой на дубликаты и использованием первого доступного слота.
    """
    try:
        # 1. Логин в целевой аккаунт
        tok, uid = None, None
        for attempt in range(3):
            tok, uid = verify_user(email, password)
            if tok:
                break
            print(f"Login attempt {attempt+1} failed, retrying...")
            time.sleep(1)

        if not tok:
            print(f"Failed to login to target after 3 attempts: {email}")
            return False

        # 2. Проверяем, есть ли уже такая машина
        existing_ids = get_existing_car_ids(tok)
        if car_id in existing_ids:
            print(f"Car {car_id} already exists in target, skipping")
            return True

        # 3. Логин в источник (используем единый SOURCE_ACCOUNT из config)
        stok, _ = verify_user(SOURCE_ACCOUNT[0], SOURCE_ACCOUNT[1])
        if not stok:
            print("Failed to login to source account")
            return False

        # 4. Получаем машину из источника
        status, text = cpm1_api(stok, "GetAllCars2", None)
        if status != 200:
            print(f"Failed to get cars from source: {status}")
            return False

        try:
            cars = json.loads(json.loads(text)['result'])
        except:
            print("Failed to parse cars from source")
            return False

        source_car = None
        for car in cars:
            if car.get('CarID', 0) == car_id:
                source_car = car
                break

        if not source_car:
            print(f"Car ID {car_id} not found in source account")
            return False

        # 5. Создаём чистую машину
        car = {
            "CarID": car_id,
            "Name": source_car.get('Name', f"Car_{car_id}"),
            "police": False,
            "engineID": 0,
            "cdi": False,
            "isLocked": False,
            "torque": 1000.0,
            "brake": 1000.0,
            "mass": 1000.0,
            "texts": ["", "", f"{uid[:8].upper()}_{car_id}_HZ"],
            "Vynils": {},
            "Colour": {"r": 0.5, "g": 0.5, "b": 0.5},
            "Wheels": {"id": 0, "colour": {"r": 0.5, "g": 0.5, "b": 0.5}},
            "isNew": True,
            "price": 0,
            "lock": False
        }

        # 6. Находим слот (если нет свободного, вернётся первый слот)
        slot = cpm1_get_garage_slot(tok)
        if not slot:
            print(f"No slot available for car {car_id}")
            return False

        # 7. Payload
        payload = {
            "ownerID": slot.get('ownerID', ''),
            "ownerName": slot.get('ownerName', ''),
            "description": slot.get('description', ''),
            "CarID": slot.get('carID', 0),
            "carGeneratedID": slot.get('carGeneratedID', ''),
            "ownerAccountID": slot.get('ownerAccountID', ''),
            "oneCar": car,
            "vynilOneCar": {},
            "loadedLocalCar": {"instanceID": random.randint(-999999, -100000)},
            "price": slot.get('price', 100),
            "SellingCar": {},
            "willReject": False,
            "dislike": 1,
            "like": 0,
            "liked": False,
            "disliked": False,
            "mode": 1,
        }

        status, text = cpm1_api(tok, 'WSPurchaseCarV3', json.dumps(payload))

        try:
            result = json.loads(text)
            if status == 200 and result.get('result') == 1:
                # Проверяем, появилась ли машина
                time.sleep(1)
                check_ids = get_existing_car_ids(tok)
                if car_id in check_ids:
                    print(f"Car {car_id} successfully injected and verified")
                    return True
                else:
                    print(f"Car {car_id} reported success but not found in garage")
                    return False
            else:
                print(f"Purchase failed for car {car_id}: {text[:100]}")
                return False
        except Exception as e:
            print(f"Purchase failed for car {car_id}: {e}")
            return False

    except Exception as e:
        print(f"Inject car error: {e}")
        return False

# ==================== AUTO INJECT ====================
def cpm1_inject_cars_auto(email, password, car_ids, progress_callback=None):
    success_count = 0
    fail_count = 0
    total = len(car_ids)

    for idx, cid in enumerate(car_ids, 1):
        try:
            res = cpm1_inject_car(email, password, cid)
            if res:
                success_count += 1
            else:
                fail_count += 1
        except Exception as e:
            print(f"Error injecting car {cid}: {e}")
            fail_count += 1

        if progress_callback:
            progress_callback(idx, total, success_count, fail_count)

        # Уменьшаем задержку
        time.sleep(0.1)

    return success_count, fail_count

# ==================== GET VALID CAR IDS ====================
def get_valid_car_ids():
    """Получить список ID машин из источника (без фильтрации)."""
    stok, _ = verify_user(SOURCE_ACCOUNT[0], SOURCE_ACCOUNT[1])
    if not stok:
        return []
    cars = cpm1_get_cars(stok)
    if not cars:
        return []
    valid_ids = [car.get('CarID', 0) for car in cars if car.get('CarID', 0) > 0]
    return sorted(set(valid_ids))

def get_total_cars_in_source():
    """Получить общее количество машин в источнике"""
    stok, _ = verify_user(SOURCE_ACCOUNT[0], SOURCE_ACCOUNT[1])
    if not stok:
        return 0
    cars = cpm1_get_cars(stok)
    return len(cars) if cars else 0