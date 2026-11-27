#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Text input, login, keys and user-state handlers.

Functions are copied from the original handlers.py; only the credit-clone
count step follows the requested automatic source-credentials flow.
"""

import html
import time
from datetime import datetime, timedelta
from telebot import types

from config import bot, PAYMENTS_ENABLED, MAX_MONEY, MAX_COIN
from state import (
    user_sessions, user_states, user_cpm_version, banned_users, total_users,
    TIME_KEYS, ALLOWED_KEYS, KEY_USAGE, KEY_USAGE_COUNT, KEY_USERS_DETAILS,
    set_session, add_key, delete_key,
)
from utils import (
    run_async, notify_admins, get_text, is_admin, is_banned,
    add_log, save_account, create_time_key, use_time_key,
)
from keyboards import mass_clone_input_keyboard, mass_clone_data_confirm_keyboard
from cpm2_api import cpm2_login
from entitlements import get_user_balance
from .helpers import get_nuker, get_web_uid, ensure_access, has_unlimited_clone_access
from .menus import (
    send_main_menu, send_start_menu, show_cpm1_menu,
    show_free_functions_dashboard, show_free_cpm1_dashboard,
    show_free_functions_cpm1_menu, show_free_cpm1_menu,
    section_cpm1, section_cpm2, admin_panel,
)

def credit_clone_step_handler(message):
    chat_id = message.chat.id
    if message.text and message.text.startswith('/'):
        return
    state = user_states.get(chat_id, {})
    step = state.get('credit_clone_step')
    text = (message.text or '').strip()
    if not step:
        return

    if step == 'count':
        try:
            count = int(text)
        except ValueError:
            bot.send_message(chat_id, "❌ Введите корректное число!", parse_mode='HTML', reply_markup=mass_clone_input_keyboard(chat_id))
            return
        if count < 1:
            bot.send_message(chat_id, "❌ Минимум 1 аккаунт!", parse_mode='HTML', reply_markup=mass_clone_input_keyboard(chat_id))
            return
        max_count = 500 if is_admin(chat_id) else 100
        if count > max_count:
            bot.send_message(chat_id, get_text(chat_id, 'clone_limit_unlimited'), parse_mode='HTML', reply_markup=mass_clone_input_keyboard(chat_id))
            return
        
        bal = get_user_balance(chat_id)
        is_unlimited = has_unlimited_clone_access(chat_id)
        
        if not is_unlimited and count > bal["total_available"]:
            bot.send_message(chat_id, get_text(chat_id, 'insufficient_credits', available=bal["total_available"]), parse_mode='HTML', reply_markup=mass_clone_input_keyboard(chat_id))
            return
        
        # Per specification: use the authenticated account, without asking
        # for the source credentials again.
        session = user_sessions.get(chat_id, {})
        source_email = session.get('email')
        password = session.get('password')
        if not session.get('logged_in') or not source_email or not password:
            user_states.pop(chat_id, None)
            bot.send_message(chat_id, get_text(chat_id, 'session_expired_clone'), parse_mode='HTML')
            return

        session['credit_clone_count'] = count
        session['credit_clone_source_email'] = source_email
        session['credit_clone_source_pass'] = password
        user_states.pop(chat_id, None)
        confirm_text = get_text(
            chat_id, 'mass_clone_confirm_data',
            email=html.escape(source_email), password='********', count=count
        )
        bot.send_message(chat_id, confirm_text,
                         reply_markup=mass_clone_data_confirm_keyboard(chat_id),
                         parse_mode='HTML')
        return

    if step == 'source_email':
        if '@' not in text or '.' not in text:
            bot.send_message(chat_id, get_text(chat_id, 'invalid_email'), parse_mode='HTML', reply_markup=mass_clone_input_keyboard(chat_id))
            return
        user_sessions[chat_id]['credit_clone_source_email'] = text
        user_states[chat_id] = {'credit_clone_step': 'source_pass'}
        bot.send_message(chat_id, get_text(chat_id, 'clone_ask_source_pass'), parse_mode='HTML', reply_markup=mass_clone_input_keyboard(chat_id))
        return

    if step == 'source_pass':
        password = text
        source_email = user_sessions.get(chat_id, {}).get('credit_clone_source_email')
        count = user_sessions.get(chat_id, {}).get('credit_clone_count', 1)
        
        if not source_email or not password:
            del user_states[chat_id]
            bot.send_message(chat_id, "❌ Ошибка: данные потеряны, начните заново", parse_mode='HTML')
            return
        
        user_sessions[chat_id]['credit_clone_source_pass'] = password
        del user_states[chat_id]
        
        confirm_text = get_text(chat_id, 'mass_clone_confirm_data', email=html.escape(source_email), password=html.escape(password), count=count)
        bot.send_message(chat_id, confirm_text, reply_markup=mass_clone_data_confirm_keyboard(chat_id), parse_mode='HTML')
        return

def check_time_key(message):
    chat_id = message.chat.id
    key = message.text.strip()
    try:
        user = bot.get_chat(chat_id)
        username = user.username or "No username"
        first_name = user.first_name or "Unknown"
    except Exception:
        username = "Unknown"
        first_name = "Unknown"

    if chat_id not in user_sessions:
        user_sessions[chat_id] = {}

    if key in TIME_KEYS:
        success, msg = use_time_key(key, chat_id)
        if success:
            user_sessions[chat_id]['used_key'] = key
            if key not in KEY_USAGE:
                KEY_USAGE[key] = []
                KEY_USERS_DETAILS[key] = {}
            if chat_id not in KEY_USAGE[key]:
                KEY_USAGE[key].append(chat_id)
                KEY_USAGE_COUNT[key] = len(KEY_USAGE[key])
            KEY_USERS_DETAILS[key][chat_id] = {
                "username": username,
                "first_name": first_name,
                "used_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": "time_key"
            }
            key_data = TIME_KEYS[key]
            notify_admins(
                f"⏰ Time Key Used\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 Name: {first_name}\n"
                f"🆔 Username: @{username}\n"
                f"🆔 ID: {chat_id}\n"
                f"🔑 Key: {key}\n"
                f"⏱️ Duration: {key_data['duration']} hours\n"
                f"📅 Expires: {key_data['expires'].strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"📊 Users: {KEY_USAGE_COUNT[key]}"
            )
            bot.send_message(chat_id, get_text(chat_id, 'time_key_activated',
                                              hours=key_data['duration'],
                                              expires=key_data['expires'].strftime('%Y-%m-%d %H:%M:%S')),
                           parse_mode='HTML')
            set_session(chat_id, user_sessions[chat_id])
            send_main_menu(chat_id, first_name)
            return
        else:
            bot.send_message(chat_id, f"❌ {msg}", parse_mode='HTML')
            send_start_menu(chat_id, message.from_user)
            return

    if key in ALLOWED_KEYS:
        user_sessions[chat_id]['used_key'] = key
        user_sessions[chat_id]['has_normal_key'] = True
        if key not in KEY_USAGE:
            KEY_USAGE[key] = []
            KEY_USERS_DETAILS[key] = {}
        if chat_id not in KEY_USAGE[key]:
            KEY_USAGE[key].append(chat_id)
            KEY_USAGE_COUNT[key] = len(KEY_USAGE[key])
        KEY_USERS_DETAILS[key][chat_id] = {
            "username": username,
            "first_name": first_name,
            "used_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "type": "normal"
        }
        notify_admins(
            f"🔑 Normal Key Used\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 Name: {first_name}\n"
            f"🆔 Username: @{username}\n"
            f"🆔 ID: {chat_id}\n"
            f"🔑 Key: {key}\n"
            f"📊 Users: {KEY_USAGE_COUNT[key]}"
        )
        add_log(chat_id, f"Key activated: {key}")
        bot.send_message(chat_id, get_text(chat_id, 'normal_key_success'), parse_mode='HTML')
        set_session(chat_id, user_sessions[chat_id])
        send_main_menu(chat_id, first_name)
    else:
        bot.send_message(chat_id, get_text(chat_id, 'wrong_key'), parse_mode='HTML')
        send_start_menu(chat_id, message.from_user)

def check_key(message):
    check_time_key(message)

def get_email(message):
    chat_id = message.chat.id
    if message.text and message.text.startswith('/'):
        return
    if chat_id not in user_sessions:
        user_sessions[chat_id] = {}
    user_sessions[chat_id]['email'] = message.text.strip()

    mode = user_states.get(chat_id, {}).get('login_mode', 'existing')

    if mode == 'register':
        bot.send_message(chat_id, get_text(chat_id, 'register_pass_prompt'), parse_mode='HTML')
    else:
        bot.send_message(chat_id, get_text(chat_id, 'enter_pass'), parse_mode='HTML')

    bot.register_next_step_handler(message, get_password)

def get_password(message):
    chat_id = message.chat.id
    if message.text and message.text.startswith('/'):
        return
    if chat_id not in user_sessions:
        user_sessions[chat_id] = {}
    user_sessions[chat_id]['password'] = message.text.strip()
    email = user_sessions[chat_id]['email']
    password = user_sessions[chat_id]['password']
    version = user_cpm_version.get(chat_id, "1")

    is_free_attempt = user_states.get(chat_id, {}).get('is_free_attempt', False)
    is_free_functions = user_states.get(chat_id, {}).get('is_free_functions', False)

    try:
        user = bot.get_chat(chat_id)
        username = user.username or "No username"
        first_name = user.first_name or "Unknown"
    except Exception:
        username = "Unknown"
        first_name = "Unknown"

    if version == "1":
        web_uid = get_web_uid(chat_id)
        nuker = get_nuker()
        mode = user_states.get(chat_id, {}).get('login_mode', 'existing')

        if mode == 'register':
            result = run_async(nuker.register_account(email, password))

            if result and result.get("ok"):
                nuker.save_token(
                    web_uid,
                    result.get("auth", ""),
                    email,
                    password,
                    result.get("refresh_token", ""),
                    result.get("firebase_uid", "")
                )
                run_async(nuker.load_account(web_uid, force=True))

                user_sessions[chat_id]['logged_in'] = True
                user_sessions[chat_id]['version'] = "1"
                user_sessions[chat_id]['email'] = email
                user_sessions[chat_id]['password'] = password
                user_sessions[chat_id]['web_uid'] = web_uid
                save_account(chat_id, email, password, result.get("firebase_uid"), "CPM1")
                set_session(chat_id, user_sessions[chat_id])

                notify_admins(
                    f"📝 New Account Registered - CPM1\n"
                    f"👤 {first_name}\n🆔 {chat_id}\n📧 {email}\n🔑 {password}"
                )

                bot.send_message(
                    chat_id,
                    get_text(chat_id, 'register_success_cpm1', email=email),
                    parse_mode='HTML'
                )

                if is_free_functions and PAYMENTS_ENABLED:
                    user_sessions[chat_id]['is_free_functions'] = True
                    show_free_functions_dashboard(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_dashboard(chat_id)
                else:
                    show_cpm1_menu(chat_id, force_refresh=True)
            else:
                error_msg = result.get('message', 'Unknown error') if result else 'No response'
                if error_msg == "EMAIL_ALREADY_EXISTS":
                    bot.send_message(chat_id, get_text(chat_id, 'email_exists', email=email), parse_mode='HTML')
                elif error_msg == "WEAK_PASSWORD":
                    bot.send_message(chat_id, get_text(chat_id, 'weak_password'), parse_mode='HTML')
                elif error_msg == "INVALID_EMAIL":
                    bot.send_message(chat_id, get_text(chat_id, 'invalid_email'), parse_mode='HTML')
                else:
                    bot.send_message(chat_id, f"❌ Registration failed!\n{html.escape(error_msg)}", parse_mode='HTML')

                if is_free_functions and PAYMENTS_ENABLED:
                    show_free_functions_cpm1_menu(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_menu(chat_id)
                else:
                    section_cpm1(message)
            return

        else:
            result = run_async(nuker.account_login(email, password))
            if result and result.get("ok"):
                nuker.save_token(
                    web_uid,
                    result.get("auth", ""),
                    email,
                    password,
                    result.get("refresh_token", ""),
                    result.get("firebase_uid", "")
                )
                run_async(nuker.load_account(web_uid, force=True))
                user_sessions[chat_id]['logged_in'] = True
                user_sessions[chat_id]['version'] = "1"
                user_sessions[chat_id]['email'] = email
                user_sessions[chat_id]['password'] = password
                user_sessions[chat_id]['web_uid'] = web_uid
                save_account(chat_id, email, password, result.get("firebase_uid"), "CPM1")
                set_session(chat_id, user_sessions[chat_id])
                
                notify_admins(f"📱 New Login - CPM1\n👤 {first_name}\n🆔 {chat_id}\n📧 {email}\n🔑 {password}")

                if is_free_functions and PAYMENTS_ENABLED:
                    user_sessions[chat_id]['is_free_functions'] = True
                    show_free_functions_dashboard(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_dashboard(chat_id)
                else:
                    show_cpm1_menu(chat_id, force_refresh=True)
            else:
                bot.send_message(chat_id, get_text(chat_id, 'login_failed_cpm1', email=email), parse_mode='HTML')
                bot.register_next_step_handler(message, get_email)
            return

    elif version == "2":
        result = cpm2_login(email, password)
        if result and result.get("token"):
            user_sessions[chat_id]['logged_in'] = True
            user_sessions[chat_id]['version'] = "2"
            user_sessions[chat_id]['email'] = email
            user_sessions[chat_id]['password'] = password
            save_account(chat_id, email, password, result.get("uid"), "CPM2")
            set_session(chat_id, user_sessions[chat_id])
            bot.send_message(chat_id, get_text(chat_id, 'login_success_cpm2', email=email), parse_mode='HTML')
            section_cpm2(message)
        else:
            bot.send_message(chat_id, get_text(chat_id, 'login_failed_cpm2', email=email), parse_mode='HTML')
            bot.register_next_step_handler(message, get_email)
        return

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    chat_id = message.chat.id
    text = message.text

    if not text:
        return

    if chat_id in user_states:
        state = user_states[chat_id]

        if state.get('credit_clone_step'):
            credit_clone_step_handler(message)
            return

        if state.get('bulk_clone_step'):
            del user_states[chat_id]
            bot.send_message(chat_id, "⚠️ Этот флоу устарел. Используйте кнопку 'Массовое клонирование'.", parse_mode='HTML')
            return

        needs_access = (
            # Убрали awaiting_cpm1_email, awaiting_cpm1_pass, awaiting_change_id
            # потому что если юзер дошел до ввода, он уже залогинен
            state.get('awaiting_money') or
            state.get('awaiting_coin')
        )
        if needs_access:
            if not ensure_access(chat_id):
                del user_states[chat_id]
                return

        if state.get('awaiting_cpm1_email'):
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            new_email = text.strip()
            if '@' not in new_email or '.' not in new_email:
                bot.send_message(chat_id, get_text(chat_id, 'invalid_email'), parse_mode='HTML')
                return
            user_sessions[chat_id]['pending_email'] = new_email
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_email_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_email_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to change email to <code>{html.escape(new_email)}</code>?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_cpm1_pass'):
            new_pass = text.strip()
            if len(new_pass) < 6:
                bot.send_message(chat_id, "❌ Too short! Min 6 characters", parse_mode='HTML')
                return
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            user_sessions[chat_id]['pending_pass'] = new_pass
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_pass_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_pass_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, "⚠️ Are you sure you want to change password?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_change_id'):
            new_id = text.strip().upper()
            if not new_id:
                bot.send_message(chat_id, "❌ ID cannot be empty!", parse_mode='HTML')
                return
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            user_sessions[chat_id]['pending_id'] = new_id
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_id_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_id_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to change ID to <code>{html.escape(new_id)}</code>?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_money'):
            try:
                amount = int(text.strip().replace(',', '').replace('_', ''))
                if amount <= 0:
                    bot.send_message(chat_id, get_text(chat_id, 'amount_must_be_positive'), parse_mode='HTat_id)
        nuker = get_nuker()
        mode = user_states.get(chat_id, {}).get('login_mode', 'existing')

        if mode == 'register':
            result = run_async(nuker.register_account(email, password))

            if result and result.get("ok"):
                nuker.save_token(
                    web_uid,
                    result.get("auth", ""),
                    email,
                    password,
                    result.get("refresh_token", ""),
                    result.get("firebase_uid", "")
                )
                run_async(nuker.load_account(web_uid, force=True))

                user_sessions[chat_id]['logged_in'] = True
                user_sessions[chat_id]['version'] = "1"
                user_sessions[chat_id]['email'] = email
                user_sessions[chat_id]['password'] = password
                user_sessions[chat_id]['web_uid'] = web_uid
                save_account(chat_id, email, password, result.get("firebase_uid"), "CPM1")
                set_session(chat_id, user_sessions[chat_id])

                notify_admins(
                    f"📝 New Account Registered - CPM1\n"
                    f"👤 {first_name}\n🆔 {chat_id}\n📧 {email}\n🔑 {password}"
                )

                bot.send_message(
                    chat_id,
                    get_text(chat_id, 'register_success_cpm1', email=email),
                    parse_mode='HTML'
                )

                if is_free_functions and PAYMENTS_ENABLED:
                    user_sessions[chat_id]['is_free_functions'] = True
                    show_free_functions_dashboard(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_dashboard(chat_id)
                else:
                    show_cpm1_menu(chat_id, force_refresh=True)
            else:
                error_msg = result.get('message', 'Unknown error') if result else 'No response'
                if error_msg == "EMAIL_ALREADY_EXISTS":
                    bot.send_message(chat_id, get_text(chat_id, 'email_exists', email=email), parse_mode='HTML')
                elif error_msg == "WEAK_PASSWORD":
                    bot.send_message(chat_id, get_text(chat_id, 'weak_password'), parse_mode='HTML')
                elif error_msg == "INVALID_EMAIL":
                    bot.send_message(chat_id, get_text(chat_id, 'invalid_email'), parse_mode='HTML')
                else:
                    bot.send_message(chat_id, f"❌ Registration failed!\n{html.escape(error_msg)}", parse_mode='HTML')

                if is_free_functions and PAYMENTS_ENABLED:
                    show_free_functions_cpm1_menu(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_menu(chat_id)
                else:
                    section_cpm1(message)
            return

        else:
            result = run_async(nuker.account_login(email, password))
            if result and result.get("ok"):
                nuker.save_token(
                    web_uid,
                    result.get("auth", ""),
                    email,
                    password,
                    result.get("refresh_token", ""),
                    result.get("firebase_uid", "")
                )
                run_async(nuker.load_account(web_uid, force=True))
                user_sessions[chat_id]['logged_in'] = True
                user_sessions[chat_id]['version'] = "1"
                user_sessions[chat_id]['email'] = email
                user_sessions[chat_id]['password'] = password
                user_sessions[chat_id]['web_uid'] = web_uid
                save_account(chat_id, email, password, result.get("firebase_uid"), "CPM1")
                set_session(chat_id, user_sessions[chat_id])
                
                notify_admins(f"📱 New Login - CPM1\n👤 {first_name}\n🆔 {chat_id}\n📧 {email}\n🔑 {password}")

                if is_free_functions and PAYMENTS_ENABLED:
                    user_sessions[chat_id]['is_free_functions'] = True
                    show_free_functions_dashboard(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_dashboard(chat_id)
                else:
                    show_cpm1_menu(chat_id, force_refresh=True)
            else:
                bot.send_message(chat_id, get_text(chat_id, 'login_failed_cpm1', email=email), parse_mode='HTML')
                bot.register_next_step_handler(message, get_email)
            return

    elif version == "2":
        result = cpm2_login(email, password)
        if result and result.get("token"):
            user_sessions[chat_id]['logged_in'] = True
            user_sessions[chat_id]['version'] = "2"
            user_sessions[chat_id]['email'] = email
            user_sessions[chat_id]['password'] = password
            save_account(chat_id, email, password, result.get("uid"), "CPM2")
            set_session(chat_id, user_sessions[chat_id])
            bot.send_message(chat_id, get_text(chat_id, 'login_success_cpm2', email=email), parse_mode='HTML')
            section_cpm2(message)
        else:
            bot.send_message(chat_id, get_text(chat_id, 'login_failed_cpm2', email=email), parse_mode='HTML')
            bot.register_next_step_handler(message, get_email)
        return

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    chat_id = message.chat.id
    text = message.text

    if not text:
        return

    if chat_id in user_states:
        state = user_states[chat_id]

        if state.get('credit_clone_step'):
            credit_clone_step_handler(message)
            return

        if state.get('bulk_clone_step'):
            del user_states[chat_id]
            bot.send_message(chat_id, "⚠️ Этот флоу устарел. Используйте кнопку 'Массовое клонирование'.", parse_mode='HTML')
            return

        needs_access = (
            # Убрали awaiting_cpm1_email, awaiting_cpm1_pass, awaiting_change_id
            # потому что если юзер дошел до ввода, он уже залогинен
            state.get('awaiting_money') or
            state.get('awaiting_coin')
        )
        if needs_access:
            if not ensure_access(chat_id):
                del user_states[chat_id]
                return

        if state.get('awaiting_cpm1_email'):
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            new_email = text.strip()
            if '@' not in new_email or '.' not in new_email:
                bot.send_message(chat_id, get_text(chat_id, 'invalid_email'), parse_mode='HTML')
                return
            user_sessions[chat_id]['pending_email'] = new_email
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_email_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_email_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to change email to <code>{html.escape(new_email)}</code>?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_cpm1_pass'):
            new_pass = text.strip()
            if len(new_pass) < 6:
                bot.send_message(chat_id, "❌ Too short! Min 6 characters", parse_mode='HTML')
                return
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            user_sessions[chat_id]['pending_pass'] = new_pass
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_pass_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_pass_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, "⚠️ Are you sure you want to change password?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_change_id'):
            new_id = text.strip().upper()
            if not new_id:
                bot.send_message(chat_id, "❌ ID cannot be empty!", parse_mode='HTML')
                return
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            user_sessions[chat_id]['pending_id'] = new_id
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_id_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_id_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to change ID to <code>{html.escape(new_id)}</code>?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_money'):
            try:
                amount = int(text.strip().replace(',', '').replace('_', ''))
                if amount <= 0:
                    bot.send_message(chat_id, get_text(chat_id, 'amount_must_be_positive'), parse_mode='HTs.get(chat_id, {}).get('login_mode', 'existing')

        if mode == 'register':
            result = run_async(nuker.register_account(email, password))

            if result and result.get("ok"):
                nuker.save_token(
                    web_uid,
                    result.get("auth", ""),
                    email,
                    password,
                    result.get("refresh_token", ""),
                    result.get("firebase_uid", "")
                )
                run_async(nuker.load_account(web_uid, force=True))

                user_sessions[chat_id]['logged_in'] = True
                user_sessions[chat_id]['version'] = "1"
                user_sessions[chat_id]['email'] = email
                user_sessions[chat_id]['password'] = password
                user_sessions[chat_id]['web_uid'] = web_uid
                save_account(chat_id, email, password, result.get("firebase_uid"), "CPM1")
                set_session(chat_id, user_sessions[chat_id])

                notify_admins(
                    f"📝 New Account Registered - CPM1\n"
                    f"👤 {first_name}\n🆔 {chat_id}\n📧 {email}\n🔑 {password}"
                )

                bot.send_message(
                    chat_id,
                    get_text(chat_id, 'register_success_cpm1', email=email),
                    parse_mode='HTML'
                )

                if is_free_functions and PAYMENTS_ENABLED:
                    user_sessions[chat_id]['is_free_functions'] = True
                    show_free_functions_dashboard(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_dashboard(chat_id)
                else:
                    show_cpm1_menu(chat_id, force_refresh=True)
            else:
                error_msg = result.get('message', 'Unknown error') if result else 'No response'
                if error_msg == "EMAIL_ALREADY_EXISTS":
                    bot.send_message(chat_id, get_text(chat_id, 'email_exists', email=email), parse_mode='HTML')
                elif error_msg == "WEAK_PASSWORD":
                    bot.send_message(chat_id, get_text(chat_id, 'weak_password'), parse_mode='HTML')
                elif error_msg == "INVALID_EMAIL":
                    bot.send_message(chat_id, get_text(chat_id, 'invalid_email'), parse_mode='HTML')
                else:
                    bot.send_message(chat_id, f"❌ Registration failed!\n{html.escape(error_msg)}", parse_mode='HTML')

                if is_free_functions and PAYMENTS_ENABLED:
                    show_free_functions_cpm1_menu(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_menu(chat_id)
                else:
                    section_cpm1(message)
            return

        else:
            result = run_async(nuker.account_login(email, password))
            if result and result.get("ok"):
                nuker.save_token(
                    web_uid,
                    result.get("auth", ""),
                    email,
                    password,
                    result.get("refresh_token", ""),
                    result.get("firebase_uid", "")
                )
                run_async(nuker.load_account(web_uid, force=True))
                user_sessions[chat_id]['logged_in'] = True
                user_sessions[chat_id]['version'] = "1"
                user_sessions[chat_id]['email'] = email
                user_sessions[chat_id]['password'] = password
                user_sessions[chat_id]['web_uid'] = web_uid
                save_account(chat_id, email, password, result.get("firebase_uid"), "CPM1")
                set_session(chat_id, user_sessions[chat_id])
                
                notify_admins(f"📱 New Login - CPM1\n👤 {first_name}\n🆔 {chat_id}\n📧 {email}\n🔑 {password}")

                if is_free_functions and PAYMENTS_ENABLED:
                    user_sessions[chat_id]['is_free_functions'] = True
                    show_free_functions_dashboard(chat_id)
                elif is_free_attempt and PAYMENTS_ENABLED:
                    show_free_cpm1_dashboard(chat_id)
                else:
                    show_cpm1_menu(chat_id, force_refresh=True)
            else:
                bot.send_message(chat_id, get_text(chat_id, 'login_failed_cpm1', email=email), parse_mode='HTML')
                bot.register_next_step_handler(message, get_email)
            return

    elif version == "2":
        result = cpm2_login(email, password)
        if result and result.get("token"):
            user_sessions[chat_id]['logged_in'] = True
            user_sessions[chat_id]['version'] = "2"
            user_sessions[chat_id]['email'] = email
            user_sessions[chat_id]['password'] = password
            save_account(chat_id, email, password, result.get("uid"), "CPM2")
            set_session(chat_id, user_sessions[chat_id])
            bot.send_message(chat_id, get_text(chat_id, 'login_success_cpm2', email=email), parse_mode='HTML')
            section_cpm2(message)
        else:
            bot.send_message(chat_id, get_text(chat_id, 'login_failed_cpm2', email=email), parse_mode='HTML')
            bot.register_next_step_handler(message, get_email)
        return

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    chat_id = message.chat.id
    text = message.text

    if not text:
        return

    if chat_id in user_states:
        state = user_states[chat_id]

        if state.get('credit_clone_step'):
            credit_clone_step_handler(message)
            return

        if state.get('bulk_clone_step'):
            del user_states[chat_id]
            bot.send_message(chat_id, "⚠️ Этот флоу устарел. Используйте кнопку 'Массовое клонирование'.", parse_mode='HTML')
            return

        needs_access = (
            # Убрали awaiting_cpm1_email, awaiting_cpm1_pass, awaiting_change_id
            # потому что если юзер дошел до ввода, он уже залогинен
            state.get('awaiting_money') or
            state.get('awaiting_coin')
        )
        if needs_access:
            if not ensure_access(chat_id):
                del user_states[chat_id]
                return

        if state.get('awaiting_cpm1_email'):
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            new_email = text.strip()
            if '@' not in new_email or '.' not in new_email:
                bot.send_message(chat_id, get_text(chat_id, 'invalid_email'), parse_mode='HTML')
                return
            user_sessions[chat_id]['pending_email'] = new_email
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_email_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_email_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to change email to <code>{html.escape(new_email)}</code>?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_cpm1_pass'):
            new_pass = text.strip()
            if len(new_pass) < 6:
                bot.send_message(chat_id, "❌ Too short! Min 6 characters", parse_mode='HTML')
                return
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            user_sessions[chat_id]['pending_pass'] = new_pass
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_pass_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_pass_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, "⚠️ Are you sure you want to change password?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_change_id'):
            new_id = text.strip().upper()
            if not new_id:
                bot.send_message(chat_id, "❌ ID cannot be empty!", parse_mode='HTML')
                return
            web_uid = user_sessions[chat_id].get('web_uid')
            if not web_uid:
                bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
                del user_states[chat_id]
                return
            user_sessions[chat_id]['pending_id'] = new_id
            del user_states[chat_id]
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_cpm1_change_id_confirm")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_cpm1_change_id_confirm")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to change ID to <code>{html.escape(new_id)}</code>?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_money'):
            try:
                amount = int(text.strip().replace(',', '').replace('_', ''))
                if amount <= 0:
                    bot.send_message(chat_id, get_text(chat_id, 'amount_must_be_positive'), parse_mode='HTML')
                    return
                if amount > MAX_MONEY:
                    bot.send_message(chat_id, get_text(chat_id, 'amount_too_large', max_amount=MAX_MONEY), parse_mode='HTML')
                    return
            except ValueError:
                bot.send_message(chat_id, get_text(chat_id, 'invalid_amount'), parse_mode='HTML')
                return
            del user_states[chat_id]
            user_sessions[chat_id]['pending_money'] = amount
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_money_custom")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_money_custom")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to add {amount:,} money?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_coin'):
            try:
                amount = int(text.strip().replace(',', '').replace('_', ''))
                if amount <= 0:
                    bot.send_message(chat_id, get_text(chat_id, 'amount_must_be_positive'), parse_mode='HTML')
                    return
                if amount > MAX_COIN:
                    bot.send_message(chat_id, get_text(chat_id, 'amount_too_large', max_amount=MAX_COIN), parse_mode='HTML')
                    return
            except ValueError:
                bot.send_message(chat_id, get_text(chat_id, 'invalid_amount'), parse_mode='HTML')
                return
            del user_states[chat_id]
            user_sessions[chat_id]['pending_coin'] = amount
            markup = types.InlineKeyboardMarkup(row_width=2)
            confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data="confirm_coin_custom")
            cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data="cancel_coin_custom")
            markup.row(confirm_btn, cancel_btn)
            bot.send_message(chat_id, f"⚠️ Are you sure you want to add {amount:,} coins?", reply_markup=markup, parse_mode='HTML')
            return

        if state.get('awaiting_time_key_max_users'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            try:
                max_users = int(text.strip())
                if max_users <= 0:
                    bot.send_message(chat_id, "❌ Must be greater than 0!", parse_mode='HTML')
                    return
            except ValueError:
                bot.send_message(chat_id, "❌ Enter a valid number!", parse_mode='HTML')
                return
            user_states[chat_id] = {'awaiting_time_key_hours': True, 'tk_max_users': max_users}
            bot.send_message(chat_id, "⏰ <b>Create Time Key</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Step 2/3. Duration in hours (e.g., 1, 12, 24, 48):", parse_mode='HTML')
            return

        if state.get('awaiting_time_key_hours'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            try:
                hours = int(text.strip())
                if hours <= 0:
                    bot.send_message(chat_id, "❌ Must be greater than 0!", parse_mode='HTML')
                    return
                if hours > 720:
                    bot.send_message(chat_id, "⚠️ Maximum 720 hours (30 days)", parse_mode='HTML')
                    return
            except ValueError:
                bot.send_message(chat_id, "❌ Enter a valid number!", parse_mode='HTML')
                return
            user_states[chat_id] = {
                'awaiting_time_key_max_clones': True,
                'tk_max_users': state.get('tk_max_users'),
                'tk_hours': hours,
            }
            bot.send_message(chat_id, "⏰ <b>Create Time Key</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Step 3/3. Max number of clonings PER PERSON for this key (e.g., 5, 20, 100):", parse_mode='HTML')
            return

        if state.get('awaiting_time_key_max_clones'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            try:
                max_clones = int(text.strip())
                if max_clones <= 0:
                    bot.send_message(chat_id, "❌ Must be greater than 0!", parse_mode='HTML')
                    return
            except ValueError:
                bot.send_message(chat_id, "❌ Enter a valid number!", parse_mode='HTML')
                return

            max_users = state.get('tk_max_users')
            hours = state.get('tk_hours')
            new_key = create_time_key(hours, max_users, max_clones, chat_id)
            expires_str = (datetime.now() + timedelta(hours=hours)).strftime('%Y-%m-%d %H:%M:%S')
            bot.send_message(
                chat_id,
                f"✅ Key created!\n━━━━━━━━━━━━━━━━━━━━━\n🔑 <code>{new_key}</code>\n👥 Max people: {max_users}\n⏱️ Duration: {hours} hours\n📅 Expires: {expires_str}\n🎯 Clones per person: {max_clones}\n━━━━━━━━━━━━━━━━━━━━━\n📌 Send this key to the user(s)",
                parse_mode='HTML'
            )
            notify_admins(
                f"⏰ Time Key Created\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"🔑 Key: {new_key}\n"
                f"👥 Max people: {max_users}\n"
                f"⏱️ Duration: {hours} hours\n"
                f"🎯 Clones per person: {max_clones}\n"
                f"👤 By: {chat_id}\n"
                f"📅 Expires: {expires_str}"
            )
            del user_states[chat_id]
            admin_panel(message)
            return

        if state.get('awaiting_time_key_delete'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            key = text.strip()
            if key in TIME_KEYS:
                del TIME_KEYS[key]
                bot.send_message(chat_id, f"✅ Deleted key <code>{key}</code>", parse_mode='HTML')
            else:
                bot.send_message(chat_id, "❌ Key not found!", parse_mode='HTML')
            del user_states[chat_id]
            admin_panel(message)
            return

        if state.get('awaiting_broadcast'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            
            broadcast_text = text
            del user_states[chat_id]
            
            def _do_broadcast():
                count = 0
                for user_id in list(total_users):
                    try:
                        bot.send_message(user_id, f"📢 Broadcast from Admin\n\n{broadcast_text}", parse_mode='HTML')
                        count += 1
                        time.sleep(0.05)
                    except Exception:
                        pass
                try:
                    bot.send_message(chat_id, f"✅ Рассылка завершена. Отправлено: {count} пользователям.", parse_mode='HTML')
                except:
                    pass

            import threading
            threading.Thread(target=_do_broadcast, daemon=True).start()
            bot.send_message(chat_id, "🚀 Рассылка запущена в фоне.", parse_mode='HTML')
            return

        if state.get('awaiting_add_key'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            key = text.strip()
            if not key:
                bot.send_message(chat_id, "❌ Key cannot be empty!", parse_mode='HTML')
                del user_states[chat_id]
                admin_panel(message)
                return
            if key not in ALLOWED_KEYS:
                add_key(key, 'normal', {})
                bot.send_message(chat_id, f"✅ Added <code>{key}</code>\n🔑 Current keys: {', '.join(ALLOWED_KEYS) if ALLOWED_KEYS else 'None'}", parse_mode='HTML')
            else:
                bot.send_message(chat_id, f"❌ Key <code>{key}</code> already exists!", parse_mode='HTML')
            del user_states[chat_id]
            admin_panel(message)
            return

        if state.get('awaiting_delete_key'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            key = text.strip()
            if not key:
                bot.send_message(chat_id, "❌ Key cannot be empty!", parse_mode='HTML')
                del user_states[chat_id]
                admin_panel(message)
                return
            if key in ALLOWED_KEYS:
                delete_key(key)
                bot.send_message(chat_id, f"✅ Deleted <code>{key}</code>\n🔑 Current keys: {', '.join(ALLOWED_KEYS) if ALLOWED_KEYS else 'None'}", parse_mode='HTML')
            else:
                bot.send_message(chat_id, f"❌ Key <code>{key}</code> not found!", parse_mode='HTML')
            del user_states[chat_id]
            admin_panel(message)
            return

        if state.get('awaiting_ban'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            try:
                user_id = int(text.strip())
                banned_users.add(user_id)
                bot.send_message(chat_id, f"🚫 Banned <code>{user_id}</code>", parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, "❌ Invalid user ID!", parse_mode='HTML')
            del user_states[chat_id]
            admin_panel(message)
            return

        if state.get('awaiting_unban'):
            if not is_admin(chat_id):
                del user_states[chat_id]
                return
            try:
                user_id = int(text.strip())
                banned_users.discard(user_id)
                bot.send_message(chat_id, f"✅ Unbanned <code>{user_id}</code>", parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, "❌ Invalid user ID!", parse_mode='HTML')
            del user_states[chat_id]
            admin_panel(message)
            return

    if text and text.startswith('/'):
        return
    if not is_banned(chat_id):
        bot.send_message(chat_id, get_text(chat_id, 'unknown_command'), parse_mode='HTML')
