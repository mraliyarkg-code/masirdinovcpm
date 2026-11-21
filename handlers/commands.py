#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Telegram bot command handlers (moved from original handlers.py)."""

import html
from datetime import datetime

from config import bot
from state import (
    user_sessions, user_languages, set_user_language,
    load_state, ALLOWED_KEYS, add_total_user,
)
from utils import run_async, get_text, is_admin, is_banned, notify_admins
from subscription import check_subscription, send_subscription_required
from keyboards import create_admin_keyboard, language_keyboard

from .helpers import ensure_access, get_nuker, get_web_uid
from .menus import send_start_menu, send_main_menu, show_cpm1_menu


@bot.message_handler(commands=['start'])
def start(message):
    chat_id = message.chat.id
    if is_banned(chat_id):
        bot.send_message(chat_id, get_text(chat_id, 'banned'), parse_mode='HTML')
        return
    
    add_total_user(chat_id)

    if chat_id not in user_languages:
        bot.send_message(
            chat_id,
            "🌍 <b>Выберите язык / Choose language:</b>",
            reply_markup=language_keyboard(),
            parse_mode='HTML'
        )
        return

    first_name = message.from_user.first_name or "User"

    ok, err = check_subscription(chat_id)
    if not ok:
        send_subscription_required(chat_id, error=err)
        return
            
    send_main_menu(chat_id, first_name)


@bot.message_handler(commands=['menu'])
def menu_command(message):
    chat_id = message.chat.id
    if is_banned(chat_id):
        return
    if not ensure_access(chat_id):
        return
    send_main_menu(chat_id, message.from_user.first_name or "User")


@bot.message_handler(commands=['admin'])
def admin_command(message):
    chat_id = message.chat.id
    try:
        user = bot.get_chat(chat_id)
        username = user.username or "No username"
        first_name = user.first_name or "Unknown"
    except Exception:
        username = "Unknown"
        first_name = "Unknown"
    notify_admins(
        f"👑 /admin command used\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Name: {first_name}\n"
        f"🆔 Username: @{username}\n"
        f"🆔 ID: {chat_id}\n"
        f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )
    if not is_admin(chat_id):
        bot.send_message(chat_id, get_text(chat_id, 'not_admin'), parse_mode='HTML')
        return
    bot.send_message(chat_id, get_text(chat_id, 'admin_panel'),
                     reply_markup=create_admin_keyboard(chat_id), parse_mode='HTML')


@bot.message_handler(commands=['forceinit'])
def force_init_command(message):
    chat_id = message.chat.id
    if not ensure_access(chat_id): return
        
    if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in'):
        bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
        return
    if user_sessions[chat_id].get('version') != "1":
        bot.send_message(chat_id, "❌ This command is only for CPM1 accounts!", parse_mode='HTML')
        return
    web_uid = user_sessions[chat_id].get('web_uid')
    if not web_uid:
        bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
        return
    nuker = get_nuker()
    loading_msg = bot.send_message(chat_id, "⏳ Initializing account...\n⏱️ Please wait...", parse_mode='HTML')
    result = run_async(nuker.force_init_account(web_uid))
    if result.get("ok"):
        bot.edit_message_text("✅ Account initialized successfully!\n\n📌 Please click 'Refresh Info'.",
                              chat_id, loading_msg.message_id, parse_mode='HTML')
        show_cpm1_menu(chat_id, force_refresh=True)
    else:
        error_msg = result.get('message', 'Unknown error')
        bot.edit_message_text(f"❌ Init failed!\n\n{html.escape(error_msg)}",
                              chat_id, loading_msg.message_id, parse_mode='HTML')


@bot.message_handler(commands=['debug'])
def debug_command(message):
    chat_id = message.chat.id
    if not ensure_access(chat_id): return
        
    if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in'):
        bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
        return
    if user_sessions[chat_id].get('version') != "1":
        bot.send_message(chat_id, "❌ This command is only for CPM1 accounts!", parse_mode='HTML')
        return
    web_uid = user_sessions[chat_id].get('web_uid')
    if not web_uid:
        bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
        return
    nuker = get_nuker()
    loading_msg = bot.send_message(chat_id, "⏳ Diagnosing account data...", parse_mode='HTML')
    result = run_async(nuker.debug_account_data(web_uid))
    if result.get("ok"):
        missing = result.get('missing_fields', [])
        missing_text = "None ✅" if not missing else ", ".join(missing)
        debug_text = f"""🔍 <b>Account Diagnostics</b>
━━━━━━━━━━━━━━━━━━━━━
👤 Name: <code>{html.escape(str(result.get('name', 'Unknown')))}</code>
💰 Money: <code>{result.get('money', 0)}</code>
🪙 Coins: <code>{result.get('coin', 0)}</code>
📊 Floats length: <code>{result.get('floats_length', 0)}</code>
📊 Integers length: <code>{result.get('integers_length', 0)}</code>
❌ Missing fields: <code>{missing_text}</code>
━━━━━━━━━━━━━━━━━━━━━"""
        bot.edit_message_text(debug_text, chat_id, loading_msg.message_id, parse_mode='HTML')
    else:
        error_msg = result.get('message', 'Unknown error')
        bot.edit_message_text(f"❌ Debug failed!\n\n{html.escape(error_msg)}",
                              chat_id, loading_msg.message_id, parse_mode='HTML')


@bot.message_handler(commands=['showcars'])
def show_cars_command(message):
    chat_id = message.chat.id
    if not ensure_access(chat_id): return
        
    if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in'):
        bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
        return
    if user_sessions[chat_id].get('version') != "1":
        bot.send_message(chat_id, "❌ This command is only for CPM1 accounts!", parse_mode='HTML')
        return
    web_uid = get_web_uid(chat_id)
    nuker = get_nuker()
    run_async(nuker.load_account(web_uid, force=True))
    email = user_sessions[chat_id].get('email')
    record = nuker.get_record(web_uid, email)
    fcar = record.get('fcar', [])
    if not fcar:
        bot.send_message(chat_id, "❌ No cars in fcar (empty list)", parse_mode='HTML')
        return
    car_list = []
    for car in fcar:
        if isinstance(car, dict):
            car_list.append(f"ID: {car.get('CarID')}, Name: {car.get('Name')}")
        else:
            car_list.append(f"Raw: {car}")
    text = "🚗 **Cars in garage (fcar):**\n" + "\n".join(car_list)
    bot.send_message(chat_id, text, parse_mode='Markdown')


@bot.message_handler(commands=['reloadkeys'])
def reload_keys_command(message):
    chat_id = message.chat.id
    if not is_admin(chat_id):
        bot.send_message(chat_id, get_text(chat_id, 'not_admin'), parse_mode='HTML')
        return
    load_state()
    bot.send_message(chat_id, f"✅ All keys reloaded!\n🔑 Keys: {', '.join(ALLOWED_KEYS) if ALLOWED_KEYS else 'None'}", parse_mode='HTML')


@bot.message_handler(commands=['listkeys'])
def list_keys_command(message):
    chat_id = message.chat.id
    if not is_admin(chat_id):
        bot.send_message(chat_id, get_text(chat_id, 'not_admin'), parse_mode='HTML')
        return
    keys_text = "🔑 **All keys:**\n"
    if ALLOWED_KEYS:
        keys_text += "\n".join([f"• `{k}`" for k in ALLOWED_KEYS])
    else:
        keys_text += "• No keys"
    bot.send_message(chat_id, keys_text, parse_mode='Markdown')


@bot.message_handler(commands=['resetlang'])
def reset_language(message):
    chat_id = message.chat.id
    user_languages.pop(chat_id, None)
    set_user_language(chat_id, 'en')
    bot.send_message(chat_id, "✅ Language reset to English", parse_mode='HTML')
    send_start_menu(chat_id, message.from_user)
