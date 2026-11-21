#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Telegram Stars checkout and successful payment handlers."""

import time

from config import bot, PAYMENTS_ENABLED
from entitlements import (
    add_package,
    get_user_balance,
    is_payment_processed,
    mark_payment_processed,
)
from utils import add_log, notify_admins

from .constants import PAYMENT_PACKAGES


@bot.pre_checkout_query_handler(func=lambda query: True)
def handle_pre_checkout_query(pre_checkout_query):
    if not PAYMENTS_ENABLED:
        bot.answer_pre_checkout_query(pre_checkout_query.id, ok=False,
                                       error_message="Payments are temporarily disabled.")
        return
    bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@bot.message_handler(content_types=['successful_payment'])
def handle_successful_payment(message):
    if not PAYMENTS_ENABLED:
        return
    chat_id = message.chat.id
    payload = message.successful_payment.invoice_payload
    total_amount = message.successful_payment.total_amount

    pkg = PAYMENT_PACKAGES.get(payload)
    if not pkg:
        bot.send_message(chat_id, "❌ Unknown package. Please contact support.", parse_mode='HTML')
        notify_admins(f"⚠️ Unknown package payment: {payload} from {chat_id}")
        return
    
    if total_amount != pkg["stars"]:
        bot.send_message(chat_id, "❌ Payment amount mismatch. Please contact support.", parse_mode='HTML')
        notify_admins(f"⚠️ Amount mismatch: user {chat_id}, expected {pkg['stars']}, got {total_amount}")
        return
    
    payment_id = getattr(message.successful_payment, 'telegram_payment_charge_id', None)
    if not payment_id:
        payment_id = f"{payload}_{total_amount}_{int(time.time())}"
    
    if is_payment_processed(chat_id, payment_id):
        bot.send_message(chat_id, "✅ This payment was already processed.", parse_mode='HTML')
        return
    
    try:
        add_package(chat_id, pkg["type"], pkg.get("amount", 0))
        mark_payment_processed(chat_id, payment_id)
    except Exception as e:
        notify_admins(f"⚠️ Failed to grant package: {e}\nUser: {chat_id}\nPayload: {payload}")
        bot.send_message(chat_id, "❌ Error granting package. Please contact support.", parse_mode='HTML')
        return
    
    add_log(chat_id, f"Purchased package: {payload} for {total_amount} stars")
    notify_admins(f"⭐️ New Package Purchase\n🆔 {chat_id}\n📦 {payload}\n💰 {total_amount} stars\n🔑 Payment ID: {payment_id}")
    
    bal = get_user_balance(chat_id)
    if bal["lifetime_unlimited"] or (bal["monthly_active"] and bal["monthly_remaining"] >= 999999):
        remaining_str = "∞"
    else:
        remaining_str = str(bal["total_available"])
    
    bot.send_message(chat_id, 
        f"✅ <b>Оплата прошла успешно!</b>\n\n"
        f"📦 Пакет: <b>{payload}</b>\n"
        f"💰 Ваш баланс: <b>{remaining_str}</b> кредитов\n\n"
        f"Спасибо за покупку!",
        parse_mode='HTML')


