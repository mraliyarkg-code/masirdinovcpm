#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import time
from datetime import datetime, timedelta
from storage import get_storage

storage = get_storage()

def get_user_balance(user_id: int) -> dict:
    """Возвращает текущий баланс пользователя с учетом всех лимитов"""
    ent = storage.get_user_entitlements(user_id)
    now = time.time()
    
    # 1. Очищаем старые бесплатные попытки (старше 24ч)
    valid_free = []
    for ts in ent["free_attempts"]:
        if now - ts < 86400: # 24 часа в секундах
            valid_free.append(ts)
    
    # Максимум 2 бесплатные попытки
    valid_free = valid_free[-2:]
    free_count = 2 - len(valid_free)
    
    # Время до следующей бесплатной
    time_to_next = 0
    if free_count == 0 and valid_free:
        time_to_next = int((valid_free[0] + 86400) - now)

    # 2. Проверяем подписки
    monthly_active = False
    monthly_remaining = 0
    if ent["monthly_expires"] and ent["monthly_expires"] > datetime.now():
        monthly_active = True
        monthly_remaining = ent["monthly_quota"]
        
    return {
        "free_available": free_count,
        "free_time_to_next": time_to_next,
        "paid_attempts": ent["paid_attempts"],
        "monthly_active": monthly_active,
        "monthly_remaining": monthly_remaining,
        "monthly_expires": ent["monthly_expires"],
        "lifetime_unlimited": ent["lifetime_unlimited"],
        "total_available": ent["paid_attempts"] + free_count + (monthly_remaining if monthly_active else 0)
    }

def consume_attempts(user_id: int, count: int) -> bool:
    """
    Списывает попытки. Возвращает True, если списание успешно.
    Сначала списываются платные/подписочные, потом бесплатные.
    """
    ent = storage.get_user_entitlements(user_id)
    balance = get_user_balance(user_id)
    
    if not balance["lifetime_unlimited"] and balance["total_available"] < count:
        return False
        
    if balance["lifetime_unlimited"]:
        return True # Бесконечность, ничего не списываем
        
    remaining_to_deduct = count
    
    # 1. Списываем с месячной подписки
    if balance["monthly_active"] and remaining_to_deduct > 0:
        deduct = min(ent["monthly_quota"], remaining_to_deduct)
        ent["monthly_quota"] -= deduct
        remaining_to_deduct -= deduct
        
    # 2. Списываем с платных попыток
    if remaining_to_deduct > 0 and ent["paid_attempts"] > 0:
        deduct = min(ent["paid_attempts"], remaining_to_deduct)
        ent["paid_attempts"] -= deduct
        remaining_to_deduct -= deduct
        
    # 3. Списываем бесплатные (записываем timestamp)
    if remaining_to_deduct > 0:
        # Берем текущие валидные бесплатные
        now = time.time()
        valid_free = [ts for ts in ent["free_attempts"] if now - ts < 86400][-2:]
        
        for _ in range(remaining_to_deduct):
            if len(valid_free) < 2:
                valid_free.append(now)
            else:
                break # Не должно произойти, если total_available правильный
        
        ent["free_attempts"] = valid_free
        
    storage.update_user_entitlements(user_id, ent)
    return True

def is_payment_processed(user_id: int, payment_id: str) -> bool:
    """Проверка, не обрабатывали ли мы уже этот чек"""
    ent = storage.get_user_entitlements(user_id)
    return payment_id in ent.get("processed_payments", [])

def mark_payment_processed(user_id: int, payment_id: str):
    ent = storage.get_user_entitlements(user_id)
    if "processed_payments" not in ent:
        ent["processed_payments"] = []
    ent["processed_payments"].append(payment_id)
    # Храним только последние 50 чеков для оптимизации
    ent["processed_payments"] = ent["processed_payments"][-50:]
    storage.update_user_entitlements(user_id, ent)

def add_package(user_id: int, package_type: str, amount: int = 0):
    """Выдача купленного пакета"""
    ent = storage.get_user_entitlements(user_id)
    
    if package_type == "paid_attempts":
        ent["paid_attempts"] += amount
    elif package_type == "monthly_unlimited":
        ent["monthly_expires"] = datetime.now() + timedelta(days=30)
        ent["monthly_quota"] = 999999  # Символизирует безлимит
    elif package_type == "monthly_limit_100":
        ent["monthly_expires"] = datetime.now() + timedelta(days=30)
        ent["monthly_quota"] = 100
    elif package_type == "monthly_limit_200":
        ent["monthly_expires"] = datetime.now() + timedelta(days=30)
        ent["monthly_quota"] = 200
    elif package_type == "lifetime_unlimited":
        ent["lifetime_unlimited"] = True
        
    storage.update_user_entitlements(user_id, ent)