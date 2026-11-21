#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Menus, dashboards and section navigation for the Telegram bot.

Functions are transferred from the original handlers.py; the CPM2 login
handler is imported lazily to avoid a circular import with messages.py.
"""

import html

from config import bot, PAYMENTS_ENABLED
from state import user_sessions, user_cpm_version, user_languages, add_total_user
from subscription import check_subscription, send_subscription_required
from utils import run_async, get_text, is_admin, is_banned
from keyboards import (
    language_keyboard,
    create_main_keyboard,
    create_cpm1_main_keyboard,
    create_free_functions_keyboard,
    create_free_functions_cpm1_keyboard,
    create_free_functions_dashboard_keyboard,
    create_free_attempt_keyboard,
    create_free_cpm1_keyboard,
    create_free_cpm1_dashboard_keyboard,
    create_cpm1_login_keyboard,
    create_cpm2_keyboard,
    create_admin_keyboard,
)
from .helpers import get_nuker, _inject_credits_into_dashboard


def route_after_language(chat_id, from_user=None):
    first_name = "User"
    if from_user is not None:
        try:
            first_name = from_user.first_name or "User"
        except Exception:
            pass

    ok, err = check_subscription(chat_id)
    if not ok:
        welcome_text = get_text(chat_id, 'welcome', first_name=html.escape(first_name))
        bot.send_message(chat_id, welcome_text, parse_mode='HTML')
        send_subscription_required(chat_id, error=err)
        return
        
    send_main_menu(chat_id, first_name)



def send_start_menu(chat_id, from_user=None):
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

    first_name = "User"
    if from_user is not None:
        try:
            first_name = from_user.first_name or "User"
        except Exception:
            pass

    send_main_menu(chat_id, first_name)



def send_main_menu(chat_id, first_name="User"):
    is_free = user_sessions.get(chat_id, {}).get('is_free_attempt', False) if PAYMENTS_ENABLED else False
    if is_free:
        menu_text = get_text(chat_id, 'free_attempt_menu')
    else:
        menu_text = get_text(chat_id, 'menu_text', first_name=html.escape(first_name))

    bot.send_message(chat_id, menu_text, reply_markup=create_main_keyboard(chat_id), parse_mode='HTML')



def show_cpm1_menu(chat_id, message=None, force_refresh=True):
    if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in') or user_sessions[chat_id].get('version') != "1":
        bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
        return
    web_uid = user_sessions[chat_id].get('web_uid')
    if not web_uid:
        bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
        return
    nuker = get_nuker()
    if force_refresh:
        email = user_sessions[chat_id].get('email')
        if email:
            ck = nuker._ck(web_uid, email)
            if ck in nuker.cache:
                del nuker.cache[ck]
        run_async(nuker.load_account(web_uid, force=True))

    info = run_async(nuker.get_account_info(web_uid, force_refresh=True))
    if not info.get('ok'):
        bot.send_message(chat_id, get_text(chat_id, 'cannot_load_data'), parse_mode='HTML')
        return

    role = "👑 Admin" if is_admin(chat_id) else "👤 User"
    money_str = f"{info.get('money', 0):,}"
    coin_str = f"{info.get('coin', 0):,}"
    car_count = info.get('car_count', 0)

    dashboard_text = get_text(chat_id, 'dashboard',
                              user_id=str(chat_id),
                              role=role,
                              name=html.escape(str(info['name'])),
                              local_id=html.escape(str(info['localID'])),
                              money=money_str,
                              coins=coin_str,
                              car_count=car_count,
                              email=html.escape(str(info['email'])))
    
    dashboard_text = _inject_credits_into_dashboard(dashboard_text, chat_id, role)

    try:
        if message:
            try:
                bot.edit_message_text(dashboard_text, chat_id, message.message_id,
                                      reply_markup=create_cpm1_main_keyboard(chat_id),
                                      parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, dashboard_text,
                                 reply_markup=create_cpm1_main_keyboard(chat_id),
                                 parse_mode='HTML')
        else:
            bot.send_message(chat_id, dashboard_text,
                             reply_markup=create_cpm1_main_keyboard(chat_id),
                             parse_mode='HTML')
    except Exception as e:
        print(f"show_cpm1_menu error: {e}")



def show_free_functions_menu(chat_id, message=None):
    text = get_text(chat_id, 'free_functions_menu')
    markup = create_free_functions_keyboard(chat_id)
    if message:
        try:
            bot.edit_message_text(text, chat_id, message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')



def show_free_functions_cpm1_menu(chat_id, message=None):
    text = get_text(chat_id, 'free_functions_section')
    markup = create_free_functions_cpm1_keyboard(chat_id)
    if message:
        try:
            bot.edit_message_text(text, chat_id, message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')



def show_free_functions_dashboard(chat_id, message=None):
    if not user_sessions.get(chat_id, {}).get('logged_in') or user_sessions.get(chat_id, {}).get('version') != "1":
        bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
        return
    web_uid = user_sessions[chat_id].get('web_uid')
    if not web_uid:
        bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
        return
    nuker = get_nuker()
    email = user_sessions[chat_id].get('email')
    if email:
        ck = nuker._ck(web_uid, email)
        if ck in nuker.cache:
            del nuker.cache[ck]
    run_async(nuker.load_account(web_uid, force=True))
    info = run_async(nuker.get_account_info(web_uid, force_refresh=True))
    if not info.get('ok'):
        bot.send_message(chat_id, get_text(chat_id, 'cannot_load_data'), parse_mode='HTML')
        return
    role = "👑 Admin" if is_admin(chat_id) else "👤 User"
    dashboard_text = get_text(chat_id, 'dashboard',
                              user_id=str(chat_id), role=role,
                              name=html.escape(str(info['name'])),
                              local_id=html.escape(str(info['localID'])),
                              money=f"{info.get('money', 0):,}",
                              coins=f"{info.get('coin', 0):,}",
                              car_count=info.get('car_count', 0),
                              email=html.escape(str(info['email'])))
    dashboard_text = _inject_credits_into_dashboard(dashboard_text, chat_id, role)
    markup = create_free_functions_dashboard_keyboard(chat_id)
    if message:
        try:
            bot.edit_message_text(dashboard_text, chat_id, message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, dashboard_text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(chat_id, dashboard_text, reply_markup=markup, parse_mode='HTML')



def show_free_attempt_menu(chat_id, message=None):
    text = get_text(chat_id, 'free_attempt_limited')
    markup = create_free_attempt_keyboard(chat_id)
    if message:
        try:
            bot.edit_message_text(text, chat_id, message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')



def show_free_cpm1_menu(chat_id, message=None):
    text = get_text(chat_id, 'free_attempt_section')
    markup = create_free_cpm1_keyboard(chat_id)
    if message:
        try:
            bot.edit_message_text(text, chat_id, message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')



def show_free_cpm1_dashboard(chat_id, message=None):
    if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in') or user_sessions[chat_id].get('version') != "1":
        bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
        return
    web_uid = user_sessions[chat_id].get('web_uid')
    if not web_uid:
        bot.send_message(chat_id, get_text(chat_id, 'session_expired'), parse_mode='HTML')
        return
    nuker = get_nuker()
    email = user_sessions[chat_id].get('email')
    if email:
        ck = nuker._ck(web_uid, email)
        if ck in nuker.cache:
            del nuker.cache[ck]
    run_async(nuker.load_account(web_uid, force=True))
    info = run_async(nuker.get_account_info(web_uid, force_refresh=True))
    if not info.get('ok'):
        bot.send_message(chat_id, get_text(chat_id, 'cannot_load_data'), parse_mode='HTML')
        return
    role = "👑 Admin" if is_admin(chat_id) else "👤 User"
    dashboard_text = get_text(chat_id, 'dashboard',
                              user_id=str(chat_id), role=role,
                              name=html.escape(str(info['name'])),
                              local_id=html.escape(str(info['localID'])),
                              money=f"{info.get('money', 0):,}",
                              coins=f"{info.get('coin', 0):,}",
                              car_count=info.get('car_count', 0),
                              email=html.escape(str(info['email'])))
    dashboard_text = _inject_credits_into_dashboard(dashboard_text, chat_id, role)
    markup = create_free_cpm1_dashboard_keyboard(chat_id)
    if message:
        try:
            bot.edit_message_text(dashboard_text, chat_id, message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, dashboard_text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(chat_id, dashboard_text, reply_markup=markup, parse_mode='HTML')



def show_current_menu(chat_id, message=None, force_refresh=True):
    if PAYMENTS_ENABLED:
        if user_sessions.get(chat_id, {}).get('is_free_functions', False):
            show_free_functions_dashboard(chat_id, message)
            return
        if user_sessions.get(chat_id, {}).get('is_free_attempt', False):
            show_free_cpm1_dashboard(chat_id, message)
            return
    show_cpm1_menu(chat_id, message, force_refresh)



def section_cpm1(message):
    chat_id = message.chat.id
    if chat_id not in user_sessions:
        user_sessions[chat_id] = {}
        
    if user_sessions[chat_id].get('logged_in') and user_sessions[chat_id].get('version') == "1":
        show_current_menu(chat_id)
        return
    bot.send_message(chat_id, get_text(chat_id, 'cpm1_access'),
                     reply_markup=create_cpm1_login_keyboard(chat_id), parse_mode='HTML')



def section_cpm2(message):
    chat_id = message.chat.id
    if chat_id not in user_sessions:
        user_sessions[chat_id] = {}
        
    if user_sessions[chat_id].get('logged_in') and user_sessions[chat_id].get('version') == "2":
        bot.send_message(chat_id, get_text(chat_id, 'cpm2_section'),
                         reply_markup=create_cpm2_keyboard(chat_id), parse_mode='HTML')
        return
    bot.send_message(chat_id, get_text(chat_id, 'cpm2_login_prompt'), parse_mode='HTML')
    user_cpm_version[chat_id] = "2"
    from .messages import get_email
    bot.register_next_step_handler(message, get_email)



def admin_panel(message):
    chat_id = message.chat.id
    if not is_admin(chat_id):
        bot.send_message(chat_id, get_text(chat_id, 'not_admin'), parse_mode='HTML')
        return
    bot.send_message(chat_id, get_text(chat_id, 'admin_panel'),
                     reply_markup=create_admin_keyboard(chat_id), parse_mode='HTML')

