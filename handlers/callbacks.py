#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""All callback-query branches from the original handlers.py.

Added the car-preview confirmation flow and authenticated-source bulk cloning
specified in the supplied refactoring requirements.
"""

import html
import io
import os
import time
import asyncio
import requests
import state
from datetime import datetime, timedelta
from telebot import types

from config import (
    bot, ADMIN_IDS, MAX_MONEY, MAX_COIN, PAYMENTS_ENABLED,
    REQUIRED_CHAT_ID, REQUIRED_CHAT_URL,
)
from state import (
    user_sessions, user_states, banned_users, total_users, user_cpm_version,
    KEY_USAGE, KEY_USAGE_COUNT, KEY_USERS_DETAILS, TIME_KEYS, TRIAL_KEYS,
    bot_status, FREE_ATTEMPT_USED, saved_accounts, user_logs,
    has_premium, set_premium, set_session, get_session, add_key, delete_key,
    load_state, ALLOWED_KEYS, use_free_attempt, get_user_language,
    set_user_language, user_languages, add_total_user,
)
from utils import (
    run_async, notify_admins, get_text, is_admin, is_banned,
    add_log, save_account, refresh_account_data,
    create_time_key, use_time_key, format_account_info,
)
from subscription import (
    check_subscription, send_subscription_required, is_user_allowed,
)
from keyboards import (
    create_main_keyboard, create_cpm1_main_keyboard,
    create_cpm1_account_keyboard, create_cpm1_vehicles_keyboard,
    create_cpm1_economy_keyboard, create_cpm1_unlocks_keyboard,
    create_cpm2_keyboard, create_unlock_cars_keyboard,
    create_unlock_auto_confirm_keyboard, create_admin_keyboard,
    start_keyboard, keys_sub_keyboard, buy_plan_keyboard,
    monthly_plans_keyboard, money_keyboard, coins_keyboard,
    create_cpm1_login_keyboard, get_cars_page_keyboard,
    get_vinyl_cars_page_keyboard, language_keyboard, subscription_keyboard,
    create_free_attempt_keyboard, create_free_cpm1_keyboard,
    create_free_cpm1_dashboard_keyboard, create_free_cpm1_economy_keyboard,
    create_free_functions_keyboard, create_free_functions_cpm1_keyboard,
    create_free_functions_dashboard_keyboard, create_free_functions_economy_keyboard,
    confirm_mass_clone_keyboard, mass_clone_input_keyboard,
    mass_clone_data_confirm_keyboard,
)
from cars_data import get_car_name, get_all_car_ids
from cpm1_api import verify_user, cpm1_inject_car, cpm1_inject_cars_auto
from cpm2_api import cpm2_login, cpm2_king_rank, generate_cpm2_account
from entitlements import (
    get_user_balance, consume_attempts, add_package,
    is_payment_processed, mark_payment_processed,
)
from .helpers import (
    has_unlimited_clone_access,
    get_nuker, get_web_uid, has_access, ensure_access,
    send_payment_invoice, execute_cpm1, ask_confirmation, send_car_preview,
)
from .menus import (
    route_after_language, send_start_menu, send_main_menu,
    show_cpm1_menu, show_free_functions_menu,
    show_free_functions_cpm1_menu, show_free_functions_dashboard,
    show_free_attempt_menu, show_free_cpm1_menu, show_free_cpm1_dashboard,
    show_current_menu, section_cpm1, section_cpm2, admin_panel,
)
from .messages import check_key, check_time_key, get_email, get_password


def _replace_preview_with_text(call, text, markup):
    """Edit a text screen or replace an image-preview message with text."""
    chat_id = call.message.chat.id
    message_id = call.message.message_id
    if getattr(call.message, 'content_type', None) == 'photo' or getattr(call.message, 'photo', None):
        try:
            bot.delete_message(chat_id, message_id)
        except Exception:
            pass
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')


@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    chat_id = call.message.chat.id
    data = call.data
    lang = get_user_language(chat_id)

    if is_banned(chat_id):
        bot.answer_callback_query(call.id, get_text(chat_id, 'banned'), show_alert=True)
        return

    # ============================================================
    # ★ ЯЗЫК
    # ============================================================
    if data == "change_language" or data == "change_language_menu":
        bot.answer_callback_query(call.id, "🌍 Language")
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        bot.send_message(chat_id, "🌍 <b>Выберите язык / Choose language:</b>",
                         reply_markup=language_keyboard(), parse_mode='HTML')
        return

    if data.startswith("lang_"):
        new_lang = data.replace("lang_", "")
        set_user_language(chat_id, new_lang)
        bot.answer_callback_query(call.id, get_text(chat_id, 'language_changed'))
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        route_after_language(chat_id, call.from_user)
        return

    if data == "back_from_language":
        bot.answer_callback_query(call.id, "🔙 Back")
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        route_after_language(chat_id, call.from_user)
        return

    # ============================================================
    # ★ ПОДПИСКА (Обработка кнопки "Проверить подписку")
    # ============================================================
    if data == "activate_free_access" or data == "check_subscription":
        bot.answer_callback_query(call.id, "🔍 Checking...")
        ok, err = check_subscription(chat_id)
        if ok:
            try:
                bot.delete_message(chat_id, call.message.message_id)
            except Exception:
                pass
            bot.send_message(chat_id, get_text(chat_id, 'sub_activated'), parse_mode='HTML')
            send_main_menu(chat_id, call.from_user.first_name or "User")
        else:
            if err:
                try:
                    bot.delete_message(chat_id, call.message.message_id)
                except Exception:
                    pass
                send_subscription_required(chat_id, error=err)
            else:
                bot.answer_callback_query(call.id, get_text(chat_id, 'sub_not_yet'), show_alert=True)
        return

    # Проверяем подписку для ВСЕХ остальных кнопок
    ok, err = check_subscription(chat_id)
    if not ok:
        bot.answer_callback_query(call.id, get_text(chat_id, 'sub_lost'), show_alert=True)
        send_subscription_required(chat_id, error=err)
        return

    # Existing Telegram messages can still contain old purchase buttons.
    # Check the actual key on every click, not just when generating keyboards.
    if data == "buy_plan_section" or data == "buy_monthly_plans_menu" or data.startswith("buy_credits_"):
        active_normal_key = bool(
            state.user_sessions.get(chat_id, {}).get('used_key') in state.ALLOWED_KEYS
            and state.user_sessions.get(chat_id, {}).get('used_key')
        )
        if active_normal_key:
            bot.answer_callback_query(
                call.id,
                "✅ Normal Key активен — покупки не требуются!" if lang == 'ru'
                else "✅ Normal Key active — no purchase needed!",
                show_alert=True,
            )
            # В старых сообщениях кнопка покупки ещё может быть видна.
            # Если пользователь нажал её из профиля CPM1, обновляем именно
            # профиль (и скрываем устаревшую кнопку), не открывая главное меню.
            markup = getattr(call.message, 'reply_markup', None)
            callback_values = {
                getattr(button, 'callback_data', None)
                for row in (getattr(markup, 'keyboard', None) or [])
                for button in row
            }
            from_account = bool(callback_values & {
                'cpm1_bulk_clone', 'cpm1_change_email', 'cpm1_change_pass',
                'cpm1_change_id', 'cpm1_fix',
            })
            if from_account:
                _replace_preview_with_text(
                    call,
                    get_text(chat_id, 'account_section'),
                    create_cpm1_account_keyboard(chat_id),
                )
            # В остальных случаях оставляем пользователя на текущем экране.
            # Никаких перенаправлений в главное меню.
            return

    # ============================================================
    # ★★★★★ ПЛАТЕЖНЫЕ ПАКЕТЫ КРЕДИТОВ ★★★★★
    # ============================================================
    if data == "buy_monthly_plans_menu":
        bot.answer_callback_query(call.id, "📅 Monthly Plans")
        text = get_text(chat_id, 'monthly_plans_menu')
        try:
            bot.edit_message_text(text, chat_id, call.message.message_id,
                                  reply_markup=monthly_plans_keyboard(chat_id), parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=monthly_plans_keyboard(chat_id), parse_mode='HTML')
        return

    if data.startswith("buy_credits_"):
        mapping = {
            "buy_credits_5": "pkg_paid_5",
            "buy_credits_10": "pkg_paid_10",
            "buy_credits_40": "pkg_paid_40",
            "buy_credits_100": "pkg_paid_100",
            "buy_credits_m100": "pkg_monthly_100",
            "buy_credits_m200": "pkg_monthly_200",
            "buy_credits_minf": "pkg_monthly_inf",
            "buy_credits_linf": "pkg_lifetime_inf",
        }
        actual_key = mapping.get(data)
        if not actual_key:
            bot.answer_callback_query(call.id, "❌ Unknown package", show_alert=True)
            return
        bot.answer_callback_query(call.id, "💰 Creating invoice...")
        send_payment_invoice(chat_id, actual_key)
        return

    if data == "buy_plan_section":
        bot.answer_callback_query(call.id, "📦 Buy Plan")
        bal = get_user_balance(chat_id)
        if bal["lifetime_unlimited"] or (bal["monthly_active"] and bal["monthly_remaining"] >= 999999):
            status = get_text(chat_id, 'profile_credits_inf')
        else:
            status = get_text(chat_id, 'profile_credits_total', total=bal["total_available"])
        
        plan_text = get_text(chat_id, 'buy_plan_text')
        plan_text = f"💰 <b>Ваш баланс:</b>\n{status}\n\n━━━━━━━━━━━━━━━━━━━━━\n\n{plan_text}"
        try:
            bot.edit_message_text(plan_text, chat_id, call.message.message_id,
                                  reply_markup=buy_plan_keyboard(chat_id), parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, plan_text, reply_markup=buy_plan_keyboard(chat_id), parse_mode='HTML')
        return

    # ============================================================
    # ★★★★★ ПОДТВЕРЖДЕНИЯ ★★★★★
    # ============================================================
    if data.startswith("confirm_"):
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass

        action = data.replace("confirm_", "")

        if action == "money_custom":
            amount = user_sessions.get(chat_id, {}).get('pending_money')
            if amount:
                del user_sessions[chat_id]['pending_money']
                if chat_id in user_states:
                    del user_states[chat_id]
                bot.answer_callback_query(call.id, f"✅ Adding {amount:,} money...")
                web_uid = get_web_uid(chat_id)
                nuker = get_nuker()
                result = run_async(nuker.set_money(web_uid, amount))
                if result and result.get("ok"):
                    bot.send_message(chat_id, f"✅ Added {amount:,} money!", parse_mode='HTML')
                else:
                    bot.send_message(chat_id, f"❌ Failed to add money!\n{result.get('message', 'Unknown error')}", parse_mode='HTML')
                show_current_menu(chat_id, call.message, force_refresh=True)
                return
            else:
                bot.answer_callback_query(call.id, "❌ No pending amount.", show_alert=True)
                return

        if action == "coin_custom":
            amount = user_sessions.get(chat_id, {}).get('pending_coin')
            if amount:
                del user_sessions[chat_id]['pending_coin']
                if chat_id in user_states:
                    del user_states[chat_id]
                bot.answer_callback_query(call.id, f"✅ Adding {amount:,} coins...")
                web_uid = get_web_uid(chat_id)
                nuker = get_nuker()
                result = run_async(nuker.set_coin(web_uid, amount))
                if result and result.get("ok"):
                    bot.send_message(chat_id, f"✅ Added {amount:,} coins!", parse_mode='HTML')
                else:
                    bot.send_message(chat_id, f"❌ Failed to add coins!\n{result.get('message', 'Unknown error')}", parse_mode='HTML')
                show_current_menu(chat_id, call.message, force_refresh=True)
                return
            else:
                bot.answer_callback_query(call.id, "❌ No pending amount.", show_alert=True)
                return

        if action == "cpm1_change_email_confirm":
            new_email = user_sessions.get(chat_id, {}).get('pending_email')
            if new_email:
                del user_sessions[chat_id]['pending_email']
                if chat_id in user_states:
                    del user_states[chat_id]
                bot.answer_callback_query(call.id, "✅ Changing email...")
                web_uid = get_web_uid(chat_id)
                nuker = get_nuker()
                result = run_async(nuker.change_email(web_uid, new_email))
                if result and result.get("ok"):
                    bot.send_message(chat_id, f"✅ {result.get('message')}", parse_mode='HTML')
                    user_sessions[chat_id]['email'] = new_email
                    set_session(chat_id, user_sessions[chat_id])
                else:
                    bot.send_message(chat_id, f"❌ Failed to change email!\n{result.get('message', 'Unknown error')}", parse_mode='HTML')
                show_current_menu(chat_id, call.message, force_refresh=True)
                return
            else:
                bot.answer_callback_query(call.id, "❌ No pending email.", show_alert=True)
                return

        if action == "cpm1_change_pass_confirm":
            new_pass = user_sessions.get(chat_id, {}).get('pending_pass')
            if new_pass:
                del user_sessions[chat_id]['pending_pass']
                if chat_id in user_states:
                    del user_states[chat_id]
                bot.answer_callback_query(call.id, "✅ Changing password...")
                web_uid = get_web_uid(chat_id)
                nuker = get_nuker()
                result = run_async(nuker.change_password(web_uid, new_pass))
                if result and result.get("ok"):
                    bot.send_message(chat_id, f"✅ {result.get('message')}", parse_mode='HTML')
                    user_sessions[chat_id]['password'] = new_pass
                    set_session(chat_id, user_sessions[chat_id])
                else:
                    bot.send_message(chat_id, f"❌ Failed to change password!\n{result.get('message', 'Unknown error')}", parse_mode='HTML')
                show_current_menu(chat_id, call.message, force_refresh=True)
                return
            else:
                bot.answer_callback_query(call.id, "❌ No pending password.", show_alert=True)
                return

        if action == "cpm1_change_id_confirm":
            new_id = user_sessions.get(chat_id, {}).get('pending_id')
            if new_id:
                del user_sessions[chat_id]['pending_id']
                if chat_id in user_states:
                    del user_states[chat_id]
                bot.answer_callback_query(call.id, "🆔 Changing ID...")
                web_uid = get_web_uid(chat_id)
                nuker = get_nuker()
                result = run_async(nuker.change_player_id(web_uid, new_id))
                if result and result.get("ok"):
                    bot.send_message(chat_id, f"✅ ID changed to <code>{html.escape(new_id)}</code>", parse_mode='HTML')
                else:
                    bot.send_message(chat_id, f"❌ Failed!\n{result.get('message', '')}", parse_mode='HTML')
                show_current_menu(chat_id, call.message, force_refresh=True)
                return
            else:
                bot.answer_callback_query(call.id, "❌ No pending ID.", show_alert=True)
                return

        pending = user_states.get(chat_id, {}).get('pending_action')
        if pending:
            feature_name = pending['feature_name']
            feature_func = pending['feature_func']
            args = pending['args']
            call_obj = pending['call']
            if chat_id in user_states:
                del user_states[chat_id]
            bot.answer_callback_query(call.id, "✅ Confirmed! Executing...")
            execute_cpm1(chat_id, call_obj, feature_name, feature_func, *args)
        else:
            bot.answer_callback_query(call.id, "❌ No pending action found.", show_alert=True)
        return

    if data.startswith("cancel_"):
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        if chat_id in user_states:
            del user_states[chat_id]
        for key in ['pending_money', 'pending_coin', 'pending_email', 'pending_pass', 'pending_id']:
            user_sessions.get(chat_id, {}).pop(key, None)
        for k in ['credit_clone_count', 'credit_clone_source_email', 'credit_clone_source_pass', 'vinyl_src_id', 'vinyl_owned_cars']:
            user_sessions.get(chat_id, {}).pop(k, None)

        bot.answer_callback_query(call.id, "❌ Action cancelled.")
        show_current_menu(chat_id, call.message, force_refresh=True)
        return

    if data == "back_to_start":
        bot.answer_callback_query(call.id, get_text(chat_id, 'btn_back'))
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        send_start_menu(chat_id, call.from_user)
        return

    if data == "buy_plan_back":
        bot.answer_callback_query(call.id, get_text(chat_id, 'btn_back'))
        try: bot.delete_message(chat_id, call.message.message_id)
        except Exception: pass
        
        if has_access(chat_id):
            bot.send_message(chat_id, get_text(chat_id, 'account_section'),
                             reply_markup=create_cpm1_account_keyboard(chat_id),
                             parse_mode='HTML')
        else:
            send_start_menu(chat_id, call.from_user)
        return

    # ★★★ УБРАН ГЛОБАЛЬНЫЙ DELETE_MESSAGE, КОТОРЫЙ ЛОМАЛ РЕДАКТИРОВАНИЕ ★★★

    if PAYMENTS_ENABLED:
        if data == "keys_section":
            bot.answer_callback_query(call.id, "🔑 Keys")
            bot.send_message(chat_id, "🔑 <b>Keys Section</b>\n━━━━━━━━━━━━━━━━━━━━━\nChoose a key type to activate:",
                             reply_markup=keys_sub_keyboard(chat_id), parse_mode='HTML')
            return

        if data == "normal_key":
            bot.answer_callback_query(call.id, "🔑 Activating...")
            bot.send_message(chat_id, get_text(chat_id, 'key_title'), parse_mode='HTML')
            bot.register_next_step_handler(call.message, check_key)
            return

        if data == "time_key":
            bot.answer_callback_query(call.id, "⏰ Enter time key...")
            bot.send_message(chat_id, get_text(chat_id, 'time_key_title'), parse_mode='HTML')
            bot.register_next_step_handler(call.message, check_time_key)
            return

    if data == "contact_owner":
        bot.answer_callback_query(call.id, "📞 Contact")
        markup = types.InlineKeyboardMarkup(row_width=1)
        if PAYMENTS_ENABLED:
            back_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_back'), callback_data="back_to_buy_plan")
        else:
            back_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_back'), callback_data="back_to_start")
        markup.row(back_btn)
        bot.send_message(chat_id, get_text(chat_id, 'contact_owner_text'), reply_markup=markup, parse_mode='HTML')
        return

    if PAYMENTS_ENABLED:
        if data == "free_functions":
            bot.answer_callback_query(call.id, "🎁 Free Functions")
            if chat_id in user_sessions:
                user_sessions[chat_id]['is_free_attempt'] = False
            show_free_functions_menu(chat_id, call.message)
            return
        if data == "free_functions_cpm1":
            bot.answer_callback_query(call.id, "📱 CPM1")
            show_free_functions_cpm1_menu(chat_id, call.message)
            return
        if data == "back_to_free_functions":
            bot.answer_callback_query(call.id, "🔙 Back")
            show_free_functions_menu(chat_id, call.message)
            return
        if data == "free_functions_login":
            bot.answer_callback_query(call.id, "🔑 Login")
            bot.send_message(chat_id, get_text(chat_id, 'login_email_prompt'), parse_mode='HTML')
            user_cpm_version[chat_id] = "1"
            user_states[chat_id] = {'login_mode': 'existing', 'is_free_functions': True}
            bot.register_next_step_handler(call.message, get_email)
            return
        if data == "free_functions_register":
            bot.answer_callback_query(call.id, "📝 Register")
            bot.send_message(chat_id, get_text(chat_id, 'register_email_prompt'), parse_mode='HTML')
            user_cpm_version[chat_id] = "1"
            user_states[chat_id] = {'login_mode': 'register', 'is_free_functions': True}
            bot.register_next_step_handler(call.message, get_email)
            return
        if data == "free_functions_economy":
            bot.answer_callback_query(call.id, "💰 Economy")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            try:
                bot.edit_message_text(get_text(chat_id, 'economy_section'),
                                      chat_id, call.message.message_id,
                                      reply_markup=create_free_functions_economy_keyboard(chat_id),
                                      parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, get_text(chat_id, 'economy_section'),
                                 reply_markup=create_free_functions_economy_keyboard(chat_id),
                                 parse_mode='HTML')
            return
        if data == "free_functions_refresh":
            bot.answer_callback_query(call.id, "🔄 Refreshing...")
            show_free_functions_dashboard(chat_id, call.message)
            return
        if data == "free_functions_logout":
            bot.answer_callback_query(call.id, "🚪 Logging out...")
            if chat_id in user_sessions:
                user_sessions[chat_id]['logged_in'] = False
                user_sessions[chat_id]['version'] = None
                user_sessions[chat_id]['email'] = None
                user_sessions[chat_id]['password'] = None
                user_sessions[chat_id]['web_uid'] = None
                user_sessions[chat_id]['is_free_functions'] = False
                user_sessions[chat_id]['used_key'] = None
                set_session(chat_id, user_sessions[chat_id])
            bot.send_message(chat_id, get_text(chat_id, 'logged_out_cpm1'), parse_mode='HTML')
            send_start_menu(chat_id, call.from_user)
            return
        if data == "free_functions_back_to_dashboard":
            bot.answer_callback_query(call.id, "🔙 Back")
            show_free_functions_dashboard(chat_id, call.message)
            return
        if data == "free_functions_money":
            bot.answer_callback_query(call.id, "💰 Add Money")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            bot.send_message(chat_id, get_text(chat_id, 'money_prompt'),
                             reply_markup=money_keyboard(chat_id), parse_mode='HTML')
            return
        if data == "free_functions_coins":
            bot.answer_callback_query(call.id, "💎 Add Coins")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            bot.send_message(chat_id, get_text(chat_id, 'coins_prompt'),
                             reply_markup=coins_keyboard(chat_id), parse_mode='HTML')
            return
        if data == "free_functions_rank":
            bot.answer_callback_query(call.id, "👑 King Rank")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            web_uid = get_web_uid(chat_id)
            nuker = get_nuker()
            result = run_async(nuker.set_rank(web_uid))
            if result and result.get("ok"):
                bot.send_message(chat_id, "✅ King Rank activated!", parse_mode='HTML')
            else:
                bot.send_message(chat_id, "❌ Failed to activate King Rank!", parse_mode='HTML')
            show_free_functions_dashboard(chat_id, call.message)
            return

        if data == "free_attempt":
            bot.answer_callback_query(call.id, "🎁 Activating free attempt...")
            if FREE_ATTEMPT_USED.get(chat_id, False):
                bot.send_message(chat_id, get_text(chat_id, 'free_attempt_used'), parse_mode='HTML')
                return
            if chat_id in user_sessions and user_sessions[chat_id].get('logged_in', False):
                bot.send_message(chat_id, "❌ You are already logged in. Please logout first.", parse_mode='HTML')
                return
            use_free_attempt(chat_id)
            if chat_id not in user_sessions:
                user_sessions[chat_id] = {}
            user_sessions[chat_id]['used_key'] = "free_attempt"
            user_sessions[chat_id]['logged_in'] = False
            user_sessions[chat_id]['is_free_attempt'] = True
            user_sessions[chat_id]['is_free_functions'] = False
            set_session(chat_id, user_sessions[chat_id])
            show_free_attempt_menu(chat_id, call.message)
            return
        if data == "free_cpm1":
            bot.answer_callback_query(call.id, "📱 CPM1")
            show_free_cpm1_menu(chat_id, call.message)
            return
        if data == "back_to_free_attempt":
            bot.answer_callback_query(call.id, "🔙 Back")
            show_free_attempt_menu(chat_id, call.message)
            return
        if data == "back_to_main_menu":
            bot.answer_callback_query(call.id, "🔙 Menu")
            if chat_id in user_sessions:
                user_sessions[chat_id]['is_free_attempt'] = False
                user_sessions[chat_id]['is_free_functions'] = False
                user_sessions[chat_id]['used_key'] = None
                set_session(chat_id, user_sessions[chat_id])
            send_start_menu(chat_id, call.from_user)
            return
        if data == "free_cpm1_login":
            bot.answer_callback_query(call.id, "🔑 Login")
            bot.send_message(chat_id, get_text(chat_id, 'login_email_prompt'), parse_mode='HTML')
            user_cpm_version[chat_id] = "1"
            user_states[chat_id] = {'login_mode': 'existing', 'is_free_attempt': True}
            bot.register_next_step_handler(call.message, get_email)
            return
        if data == "free_cpm1_register":
            bot.answer_callback_query(call.id, "📝 Register")
            bot.send_message(chat_id, get_text(chat_id, 'register_email_prompt'), parse_mode='HTML')
            user_cpm_version[chat_id] = "1"
            user_states[chat_id] = {'login_mode': 'register', 'is_free_attempt': True}
            bot.register_next_step_handler(call.message, get_email)
            return
        if data == "free_cpm1_section_account":
            bot.answer_callback_query(call.id, "👤 Account")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            try:
                bot.edit_message_text(get_text(chat_id, 'account_section'),
                                      chat_id, call.message.message_id,
                                      reply_markup=create_cpm1_account_keyboard(chat_id),
                                      parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, get_text(chat_id, 'account_section'),
                                 reply_markup=create_cpm1_account_keyboard(chat_id),
                                 parse_mode='HTML')
            return
        if data == "free_cpm1_section_vehicles":
            bot.answer_callback_query(call.id, "🚗 Vehicles")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            try:
                bot.edit_message_text(get_text(chat_id, 'vehicles_section'),
                                      chat_id, call.message.message_id,
                                      reply_markup=create_cpm1_vehicles_keyboard(chat_id),
                                      parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, get_text(chat_id, 'vehicles_section'),
                                 reply_markup=create_cpm1_vehicles_keyboard(chat_id),
                                 parse_mode='HTML')
            return
        if data == "free_cpm1_section_economy":
            bot.answer_callback_query(call.id, "💰 Economy")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            try:
                bot.edit_message_text(get_text(chat_id, 'economy_section'),
                                      chat_id, call.message.message_id,
                                      reply_markup=create_free_cpm1_economy_keyboard(chat_id),
                                      parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, get_text(chat_id, 'economy_section'),
                                 reply_markup=create_free_cpm1_economy_keyboard(chat_id),
                                 parse_mode='HTML')
            return
        if data == "free_cpm1_section_unlocks":
            bot.answer_callback_query(call.id, "🔓 Unlocks")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            try:
                bot.edit_message_text(get_text(chat_id, 'unlocks_section'),
                                      chat_id, call.message.message_id,
                                      reply_markup=create_cpm1_unlocks_keyboard(chat_id),
                                      parse_mode='HTML')
            except Exception:
                bot.send_message(chat_id, get_text(chat_id, 'unlocks_section'),
                                 reply_markup=create_cpm1_unlocks_keyboard(chat_id),
                                 parse_mode='HTML')
            return
        if data == "free_cpm1_refresh":
            bot.answer_callback_query(call.id, "🔄 Refreshing...")
            show_free_cpm1_dashboard(chat_id, call.message)
            return
        if data == "free_cpm1_logout":
            bot.answer_callback_query(call.id, "🚪 Logging out...")
            if chat_id in user_sessions:
                user_sessions[chat_id]['logged_in'] = False
                user_sessions[chat_id]['version'] = None
                user_sessions[chat_id]['email'] = None
                user_sessions[chat_id]['password'] = None
                user_sessions[chat_id]['web_uid'] = None
                user_sessions[chat_id]['is_free_attempt'] = False
                user_sessions[chat_id]['used_key'] = None
                set_session(chat_id, user_sessions[chat_id])
            bot.send_message(chat_id, get_text(chat_id, 'logged_out_cpm1'), parse_mode='HTML')
            send_start_menu(chat_id, call.from_user)
            return
        if data == "free_cpm1_back_to_dashboard":
            bot.answer_callback_query(call.id, "🔙 Back")
            show_free_cpm1_dashboard(chat_id, call.message)
            return
        if data == "free_cpm1_money":
            bot.answer_callback_query(call.id, "💰 Add Money")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            bot.send_message(chat_id, get_text(chat_id, 'money_prompt'),
                             reply_markup=money_keyboard(chat_id), parse_mode='HTML')
            return
        if data == "free_cpm1_coins":
            bot.answer_callback_query(call.id, "💎 Add Coins")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            bot.send_message(chat_id, get_text(chat_id, 'coins_prompt'),
                             reply_markup=coins_keyboard(chat_id), parse_mode='HTML')
            return
        if data == "free_cpm1_rank":
            bot.answer_callback_query(call.id, "👑 King Rank")
            if not user_sessions.get(chat_id, {}).get('logged_in'):
                bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
                return
            web_uid = get_web_uid(chat_id)
            nuker = get_nuker()
            result = run_async(nuker.set_rank(web_uid))
            if result and result.get("ok"):
                bot.send_message(chat_id, "✅ King Rank activated!", parse_mode='HTML')
            else:
                bot.send_message(chat_id, "❌ Failed to activate King Rank!", parse_mode='HTML')
            show_free_cpm1_dashboard(chat_id, call.message)
            return

    if data == "cpm1_login_existing":
        bot.answer_callback_query(call.id, "🔑 Login")
        bot.send_message(chat_id, get_text(chat_id, 'login_email_prompt'), parse_mode='HTML')
        user_cpm_version[chat_id] = "1"
        user_states[chat_id] = {'login_mode': 'existing'}
        bot.register_next_step_handler(call.message, get_email)
        return

    if data == "cpm1_register_new":
        bot.answer_callback_query(call.id, "📝 Register")
        bot.send_message(chat_id, get_text(chat_id, 'register_email_prompt'), parse_mode='HTML')
        user_cpm_version[chat_id] = "1"
        user_states[chat_id] = {'login_mode': 'register'}
        bot.register_next_step_handler(call.message, get_email)
        return

    if data == "section_cpm1":
        section_cpm1(call.message)
        return
    if data == "section_cpm2":
        section_cpm2(call.message)
        return
    if data == "back_main":
        send_main_menu(chat_id, call.from_user.first_name or "User")
        return

    if data == "cpm1_section_account":
        bot.answer_callback_query(call.id, "👤 Account")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        try:
            bot.edit_message_text(get_text(chat_id, 'account_section'),
                                  chat_id, call.message.message_id,
                                  reply_markup=create_cpm1_account_keyboard(chat_id),
                                  parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, get_text(chat_id, 'account_section'),
                             reply_markup=create_cpm1_account_keyboard(chat_id),
                             parse_mode='HTML')
        return

    if data == "cpm1_section_vehicles":
        bot.answer_callback_query(call.id, "🚗 Vehicles")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        try:
            bot.edit_message_text(get_text(chat_id, 'vehicles_section'),
                                  chat_id, call.message.message_id,
                                  reply_markup=create_cpm1_vehicles_keyboard(chat_id),
                                  parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, get_text(chat_id, 'vehicles_section'),
                             reply_markup=create_cpm1_vehicles_keyboard(chat_id),
                             parse_mode='HTML')
        return

    if data == "cpm1_section_economy":
        bot.answer_callback_query(call.id, "💰 Economy")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        try:
            bot.edit_message_text(get_text(chat_id, 'economy_section'),
                                  chat_id, call.message.message_id,
                                  reply_markup=create_cpm1_economy_keyboard(chat_id),
                                  parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, get_text(chat_id, 'economy_section'),
                             reply_markup=create_cpm1_economy_keyboard(chat_id),
                             parse_mode='HTML')
        return

    if data == "cpm1_section_unlocks":
        bot.answer_callback_query(call.id, "🔓 Unlocks")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        try:
            bot.edit_message_text(get_text(chat_id, 'unlocks_section'),
                                  chat_id, call.message.message_id,
                                  reply_markup=create_cpm1_unlocks_keyboard(chat_id),
                                  parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, get_text(chat_id, 'unlocks_section'),
                             reply_markup=create_cpm1_unlocks_keyboard(chat_id),
                             parse_mode='HTML')
        return

    if data == "cpm1_back_main":
        bot.answer_callback_query(call.id, get_text(chat_id, 'btn_back'))
        show_cpm1_menu(chat_id, call.message, force_refresh=True)
        return

    if data == "logout_cpm1":
        bot.answer_callback_query(call.id, "🚪 Logging out...")
        if chat_id in user_sessions:
            user_sessions[chat_id]['logged_in'] = False
            user_sessions[chat_id]['version'] = None
            user_sessions[chat_id]['email'] = None
            user_sessions[chat_id]['password'] = None
            user_sessions[chat_id]['web_uid'] = None
            user_sessions[chat_id]['has_normal_key'] = bool(user_sessions[chat_id].get('used_key') in state.ALLOWED_KEYS)
            if user_sessions[chat_id].get('is_free_attempt', False):
                user_sessions[chat_id]['is_free_attempt'] = False
                user_sessions[chat_id]['used_key'] = None
            set_session(chat_id, user_sessions[chat_id])
        bot.send_message(chat_id, get_text(chat_id, 'logged_out_cpm1'), parse_mode='HTML')
        send_start_menu(chat_id, call.from_user)
        return

    web_uid = get_web_uid(chat_id)

    if data == "refresh_account":
        bot.answer_callback_query(call.id, "🔄 Refreshing...")
        if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in') or user_sessions[chat_id].get('version') != "1":
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        loading_msg = bot.send_message(chat_id, "🔄 Refreshing account data from server...\n⏱️ Please wait...", parse_mode='HTML')
        try:
            success, msg = refresh_account_data(chat_id)
            if success:
                bot.delete_message(chat_id, loading_msg.message_id)
                bot.send_message(chat_id, "✅ Account data refreshed successfully!", parse_mode='HTML')
                show_cpm1_menu(chat_id, call.message, force_refresh=True)
            else:
                bot.edit_message_text(f"❌ Failed to refresh account data!\n{msg}", chat_id, loading_msg.message_id, parse_mode='HTML')
                show_cpm1_menu(chat_id, call.message, force_refresh=True)
        except Exception as e:
            bot.edit_message_text(f"❌ Error refreshing data!\n{str(e)}", chat_id, loading_msg.message_id, parse_mode='HTML')
            show_cpm1_menu(chat_id, call.message, force_refresh=True)
        return

    if data == "cpm1_unlock_all_cars":
        ask_confirmation(chat_id, call, "Unlock All Cars", get_nuker().unlock_all_cars)
        return

    if data == "cpm1_unlock_specific_car":
        bot.answer_callback_query(call.id, "🚗 Select a car")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        user_sessions[chat_id]['unlock_car_page'] = 0
        markup, page, total_pages, start, end = get_cars_page_keyboard(0, 10, chat_id)
        text = get_text(chat_id, 'select_car', page=page+1, total_pages=total_pages,
               start=start, end=end, total_cars=len(get_all_car_ids()))
        try:
            bot.edit_message_text(text, chat_id, call.message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
        return

    if data.startswith("unlock_car_page_"):
        page = int(data.replace("unlock_car_page_", ""))
        user_sessions[chat_id]['unlock_car_page'] = page
        markup, page, total_pages, start, end = get_cars_page_keyboard(page, 10, chat_id)
        text = get_text(chat_id, 'select_car', page=page+1, total_pages=total_pages,
                       start=start, end=end, total_cars=len(get_all_car_ids()))
        _replace_preview_with_text(call, text, markup)
        return

    if data.startswith("unlock_car_select_"):
        parts = data.split("_")
        car_id = int(parts[3])
        page = int(parts[4]) if len(parts) > 4 else 0
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.answer_callback_query(call.id, get_text(chat_id, 'must_login'), show_alert=True)
            return

        car_name = get_car_name(car_id, get_user_language(chat_id))
        text = get_text(chat_id, 'unlock_preview', car_name=car_name, car_id=car_id)
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.row(types.InlineKeyboardButton(get_text(chat_id, 'btn_yes_unlock'), callback_data=f"unlock_car_confirm_{car_id}_{page}"))
        markup.row(types.InlineKeyboardButton(get_text(chat_id, 'btn_back_list'), callback_data=f"unlock_car_page_{page}"))
        send_car_preview(chat_id, call.message.message_id, car_id, text, markup)
        bot.answer_callback_query(call.id)
        return

    if data.startswith("unlock_car_confirm_"):
        parts = data.split("_")
        car_id = int(parts[3])
        page = int(parts[4]) if len(parts) > 4 else 0
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.answer_callback_query(call.id, get_text(chat_id, 'must_login'), show_alert=True)
            return
        bot.answer_callback_query(call.id, f"🔓 Unlocking car {car_id}...")
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        msg = bot.send_message(chat_id, get_text(chat_id, 'unlocking_car', car_id=car_id), parse_mode='HTML')
        result = run_async(get_nuker().unlock_specific_car(get_web_uid(chat_id), car_id))
        if result and result.get('ok'):
            bot.edit_message_text(get_text(chat_id, 'car_unlocked', car_id=car_id),
                                  chat_id, msg.message_id, parse_mode='HTML')
        else:
            error_msg = result.get('message', 'Unknown error') if result else 'No response'
            bot.edit_message_text(get_text(chat_id, 'car_unlock_failed', car_id=car_id, error=html.escape(error_msg)),
                                  chat_id, msg.message_id, parse_mode='HTML')
        markup, page, total_pages, start, end = get_cars_page_keyboard(page, 10, chat_id)
        text = get_text(chat_id, 'select_car', page=page+1, total_pages=total_pages,
                        start=start, end=end, total_cars=len(get_all_car_ids()))
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
        return

    if data == "cpm1_vinyl_start":
        bot.answer_callback_query(call.id, "🎨 Design Transfer")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return

        nuker = get_nuker()
        run_async(nuker.load_account(get_web_uid(chat_id), force=True))
        cars_result = run_async(nuker.verify_and_count_cars(get_web_uid(chat_id)))

        if not cars_result.get("ok") or not cars_result.get("cars"):
            bot.send_message(chat_id, get_text(chat_id, 'vinyl_no_cars'), parse_mode='HTML')
            return

        owned_cars = cars_result["cars"]
        user_sessions[chat_id]['vinyl_owned_cars'] = owned_cars  # ★ СОХРАНЯЕМ СПИСОК В ПАМЯТЬ
        
        markup, page, total_pages, _, _ = get_vinyl_cars_page_keyboard(owned_cars, 0, 10, chat_id, is_source=True)
        text = get_text(chat_id, 'vinyl_select_source') + f"\n\n📄 <b>Страница {page + 1} из {total_pages}</b>"

        try:
            bot.edit_message_text(text, chat_id, call.message.message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
        return

    if data.startswith("vinyl_src_") and not data.startswith("vinyl_src_confirm_"):
        parts = data.split("_")
        src_car_id = int(parts[2])
        page = int(parts[3])
        owned_cars = user_sessions.get(chat_id, {}).get('vinyl_owned_cars', [])
        if src_car_id not in owned_cars:
            bot.answer_callback_query(call.id, get_text(chat_id, 'vinyl_no_cars'), show_alert=True)
            return
        car_name = get_car_name(src_car_id, get_user_language(chat_id))
        text = get_text(chat_id, 'vinyl_preview_source', car_name=car_name, car_id=src_car_id)
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.row(types.InlineKeyboardButton(get_text(chat_id, 'btn_yes_select'), callback_data=f"vinyl_src_confirm_{src_car_id}_{page}"))
        markup.row(types.InlineKeyboardButton(get_text(chat_id, 'btn_back_list'), callback_data=f"vinyl_page_src_{page}"))
        send_car_preview(chat_id, call.message.message_id, src_car_id, text, markup)
        bot.answer_callback_query(call.id)
        return

    if data.startswith("vinyl_src_confirm_"):
        parts = data.split("_")
        src_car_id = int(parts[3])
        owned_cars = user_sessions.get(chat_id, {}).get('vinyl_owned_cars', [])
        if src_car_id not in owned_cars:
            bot.answer_callback_query(call.id, get_text(chat_id, 'vinyl_no_cars'), show_alert=True)
            return
        user_sessions[chat_id]['vinyl_src_id'] = src_car_id
        target_cars = [c for c in owned_cars if c != src_car_id]
        if not target_cars:
            bot.answer_callback_query(call.id, get_text(chat_id, 'vinyl_no_cars'), show_alert=True)
            return
        bot.answer_callback_query(call.id, "✅ Source selected")
        markup, p, tp, _, _ = get_vinyl_cars_page_keyboard(target_cars, 0, 10, chat_id, is_source=False)
        src_name = get_car_name(src_car_id, get_user_language(chat_id))
        text = get_text(chat_id, 'vinyl_select_target', source_name=src_name) + f"\n\n📄 <b>Страница {p + 1} из {tp}</b>"
        _replace_preview_with_text(call, text, markup)
        return

    if data.startswith("vinyl_tgt_") and not data.startswith("vinyl_tgt_confirm_"):
        parts = data.split("_")
        tgt_car_id = int(parts[2])
        page = int(parts[3])
        src_car_id = user_sessions.get(chat_id, {}).get('vinyl_src_id')
        owned_cars = user_sessions.get(chat_id, {}).get('vinyl_owned_cars', [])
        if not src_car_id or tgt_car_id not in owned_cars or src_car_id == tgt_car_id:
            bot.answer_callback_query(call.id, "❌ Session expired or invalid car", show_alert=True)
            return
        car_name = get_car_name(tgt_car_id, get_user_language(chat_id))
        text = get_text(chat_id, 'vinyl_preview_target', car_name=car_name, car_id=tgt_car_id)
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.row(types.InlineKeyboardButton(get_text(chat_id, 'btn_yes_select'), callback_data=f"vinyl_tgt_confirm_{tgt_car_id}_{page}"))
        markup.row(types.InlineKeyboardButton(get_text(chat_id, 'btn_back_list'), callback_data=f"vinyl_page_tgt_{page}"))
        send_car_preview(chat_id, call.message.message_id, tgt_car_id, text, markup)
        bot.answer_callback_query(call.id)
        return

    if data.startswith("vinyl_tgt_confirm_"):
        parts = data.split("_")
        tgt_car_id = int(parts[3])
        src_car_id = user_sessions.get(chat_id, {}).get('vinyl_src_id')
        owned_cars = user_sessions.get(chat_id, {}).get('vinyl_owned_cars', [])
        if not src_car_id or tgt_car_id not in owned_cars or src_car_id == tgt_car_id:
            bot.answer_callback_query(call.id, "❌ Session expired or invalid car", show_alert=True)
            return
        src_name = get_car_name(src_car_id, get_user_language(chat_id))
        tgt_name = get_car_name(tgt_car_id, get_user_language(chat_id))
        summary_text = get_text(chat_id, 'vinyl_summary', src_name=src_name, tgt_name=tgt_name)
        bot.answer_callback_query(call.id, "🎨 Transferring...")
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except Exception:
            pass
        msg = bot.send_message(chat_id, summary_text + "\n\n⏳ <i>Transferring vinyls...</i>", parse_mode='HTML')
        nuker = get_nuker()
        result = run_async(nuker.transfer_vinyl(get_web_uid(chat_id), src_car_id, tgt_car_id))
        if result and result.get('ok'):
            bot.edit_message_text(get_text(chat_id, 'vinyl_success', source_name=src_name, target_name=tgt_name),
                                  chat_id, msg.message_id, parse_mode='HTML')
        else:
            bot.edit_message_text(get_text(chat_id, 'vinyl_failed', error=html.escape(result.get('message', 'Unknown') if result else 'No response')),
                                  chat_id, msg.message_id, parse_mode='HTML')
        user_sessions[chat_id].pop('vinyl_src_id', None)
        user_sessions[chat_id].pop('vinyl_owned_cars', None)
        bot.send_message(chat_id, get_text(chat_id, 'vehicles_section'),
                         reply_markup=create_cpm1_vehicles_keyboard(chat_id), parse_mode='HTML')
        return

    if data.startswith("vinyl_page_"):
        parts = data.split("_")
        is_source = (parts[2] == "src")
        page = int(parts[3])

        # ★ БЕРЕМ МАШИНЫ ИЗ ПАМЯТИ, А НЕ ИЗ ИГРЫ
        owned_cars = user_sessions.get(chat_id, {}).get('vinyl_owned_cars', [])
        
        if not owned_cars:
            bot.answer_callback_query(call.id, "❌ Список машин устарел. Начните заново.", show_alert=True)
            return

        if not is_source:
            src_car_id = user_sessions.get(chat_id, {}).get('vinyl_src_id')
            owned_cars = [c for c in owned_cars if c != src_car_id]

        bot.answer_callback_query(call.id, "📄 Page")
        markup, p, tp, _, _ = get_vinyl_cars_page_keyboard(owned_cars, page, 10, chat_id, is_source=is_source)

        if is_source:
            text = get_text(chat_id, 'vinyl_select_source')
        else:
            src_car_id = user_sessions.get(chat_id, {}).get('vinyl_src_id')
            src_name = get_car_name(src_car_id, get_user_language(chat_id))
            text = get_text(chat_id, 'vinyl_select_target', source_name=src_name)

        # ★ ДОБАВЛЯЕМ НОМЕР СТРАНИЦЫ В ТЕКСТ
        text += f"\n\n📄 <b>Страница {page + 1} из {tp}</b>"

        _replace_preview_with_text(call, text, markup)
        return

    if data == "cpm1_fix":
        ask_confirmation(chat_id, call, "Fix Account", get_nuker().fix_account)
        return
    if data == "cpm1_rank_advanced":
        ask_confirmation(chat_id, call, "Advanced King Rank", get_nuker().set_rank)
        return
    if data == "cpm1_w16":
        ask_confirmation(chat_id, call, "W16 Engine", get_nuker().unlock_w16)
        return
    if data == "cpm1_horns":
        ask_confirmation(chat_id, call, "Horns", get_nuker().unlock_horns)
        return
    if data == "cpm1_fuel":
        bot.answer_callback_query(call.id, "⛽ Function temporarily disabled!", show_alert=True)
        return
    if data == "cpm1_damage":
        bot.answer_callback_query(call.id, "🛡️ Function temporarily disabled!", show_alert=True)
        return
    if data == "cpm1_unlock_equip_male":
        bot.answer_callback_query(call.id, "👨 Function temporarily disabled!", show_alert=True)
        return
    if data == "cpm1_unlock_equip_female":
        bot.answer_callback_query(call.id, "👩 Function temporarily disabled!", show_alert=True)
        return
    if data == "cpm1_smoke":
        ask_confirmation(chat_id, call, "Smoke", get_nuker().unlock_smoke)
        return
    if data == "cpm1_unlock_animations":
        ask_confirmation(chat_id, call, "Unlock Animations", get_nuker().unlock_animations)
        return
    if data == "cpm1_unlock_wheels":
        ask_confirmation(chat_id, call, "Unlock Wheels", get_nuker().unlock_wheels)
        return
    if data == "cpm1_unlock_houses":
        ask_confirmation(chat_id, call, "Unlock Houses", get_nuker().unlock_houses)
        return
    if data == "cpm1_complete_levels":
        ask_confirmation(chat_id, call, "Complete Levels", get_nuker().complete_all_levels)
        return
    if data == "cpm1_ultimate":
        ask_confirmation(chat_id, call, "Ultimate Unlock", get_nuker().unlock_all_features)
        return

    if data == "cpm1_change_email":
        bot.answer_callback_query(call.id, "📧 Change Email")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        bot.send_message(chat_id, get_text(chat_id, 'change_email_prompt'), parse_mode='HTML')
        user_states[chat_id] = {'awaiting_cpm1_email': True}
        return

    if data == "cpm1_change_pass":
        bot.answer_callback_query(call.id, "🔑 Change Password")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        bot.send_message(chat_id, get_text(chat_id, 'change_pass_prompt'), parse_mode='HTML')
        user_states[chat_id] = {'awaiting_cpm1_pass': True}
        return

    if data == "cpm1_change_id":
        bot.answer_callback_query(call.id, "🆔 Change ID")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        bot.send_message(chat_id, get_text(chat_id, 'change_id_prompt'), parse_mode='HTML')
        user_states[chat_id] = {'awaiting_change_id': True}
        return

    if data == "cpm1_bulk_clone":
        bot.answer_callback_query(call.id, "👥 Mass Cloning")
        session = user_sessions.get(chat_id, {})
        if not session.get('logged_in') or not session.get('email') or not session.get('password'):
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton(get_text(chat_id, 'btn_login_again'), callback_data="cpm1_login_existing"))
            bot.send_message(chat_id, get_text(chat_id, 'session_expired_clone'), reply_markup=markup, parse_mode='HTML')
            return
        bot.send_message(chat_id, get_text(chat_id, 'confirm_mass_clone_msg'),
                         reply_markup=confirm_mass_clone_keyboard(chat_id), parse_mode='HTML')
        return

    if data == "mass_clone_yes":
        bot.answer_callback_query(call.id, "✅ Confirmed")
        try: bot.delete_message(chat_id, call.message.message_id)
        except: pass
        
        bal = get_user_balance(chat_id)
        is_unlimited = has_unlimited_clone_access(chat_id)
        
        if not is_unlimited and bal["total_available"] <= 0:
            bot.send_message(chat_id, get_text(chat_id, 'insufficient_credits', available=0), parse_mode='HTML')
            return
        
        max_count = 100 if is_unlimited else min(bal["total_available"], 100)
        available_str = "∞" if is_unlimited else str(bal["total_available"])
        
        if is_unlimited:
            bot.send_message(chat_id, get_text(chat_id, 'clone_limit_unlimited'), parse_mode='HTML')
        
        bot.send_message(chat_id, get_text(chat_id, 'clone_ask_count', available=available_str, max_limit=max_count), reply_markup=mass_clone_input_keyboard(chat_id), parse_mode='HTML')
        user_states[chat_id] = {'credit_clone_step': 'count'}
        return

    if data == "mass_clone_change":
        bot.answer_callback_query(call.id, "✏️ Change Data")
        try: bot.delete_message(chat_id, call.message.message_id)
        except: pass
        
        user_sessions.get(chat_id, {}).pop('credit_clone_source_email', None)
        user_sessions.get(chat_id, {}).pop('credit_clone_source_pass', None)
        
        bal = get_user_balance(chat_id)
        is_unlimited = has_unlimited_clone_access(chat_id)
        max_count = 100 if is_unlimited else min(bal["total_available"], 100)
        available_str = "∞" if is_unlimited else str(bal["total_available"])
        
        bot.send_message(chat_id, get_text(chat_id, 'clone_ask_count', available=available_str, max_limit=max_count), reply_markup=mass_clone_input_keyboard(chat_id), parse_mode='HTML')
        user_states[chat_id] = {'credit_clone_step': 'count'}
        return

    if data == "mass_clone_run":
        bot.answer_callback_query(call.id, "🚀 Starting...")
        try: bot.delete_message(chat_id, call.message.message_id)
        except: pass
        
        source_email = user_sessions.get(chat_id, {}).get('credit_clone_source_email')
        password = user_sessions.get(chat_id, {}).get('credit_clone_source_pass')
        count = user_sessions.get(chat_id, {}).get('credit_clone_count', 1)
        
        if not source_email or not password:
            bot.send_message(chat_id, "❌ Ошибка: данные потеряны", parse_mode='HTML')
            return
            
        for k in ['credit_clone_source_email', 'credit_clone_source_pass', 'credit_clone_count']:
            user_sessions.get(chat_id, {}).pop(k, None)
            
        loading_msg = bot.send_message(chat_id, get_text(chat_id, 'bulk_clone_in_progress', count=count), parse_mode='HTML')
        nuker = get_nuker()
        
        def progress_cb(msg):
            try: bot.edit_message_text(msg, chat_id, loading_msg.message_id, parse_mode='HTML')
            except: pass
        
        try:
            result = run_async(nuker.bulk_clone_to_new_accounts(source_email, password, count, progress_callback=progress_cb))
        except Exception as e:
            bot.edit_message_text(f"❌ Ошибка клонирования: {html.escape(str(e))}", chat_id, loading_msg.message_id, parse_mode='HTML')
            return
        
        successful = result.get("success", 0) if result else 0
        failed = result.get("fail", 0) if result else count
        
        is_unlimited = has_unlimited_clone_access(chat_id)
        charged = 0 if is_unlimited else successful
        if charged > 0:
            if not consume_attempts(chat_id, charged):
                notify_admins(f"⚠️ Credit deduction failed for user {chat_id}: {charged} credits")
                bot.send_message(chat_id, "⚠️ Клонирование выполнено, но возникла ошибка списания кредитов. Обратитесь к поддержке.")
                return

        new_bal = get_user_balance(chat_id)
        remaining = "∞" if has_unlimited_clone_access(chat_id) else new_bal["total_available"]

        report = get_text(chat_id, 'clone_success_report', success=successful, fail=failed, charged=charged, remaining=remaining)
        bot.edit_message_text(report, chat_id, loading_msg.message_id, parse_mode='HTML')
        
        if result and result.get("accounts"):
            try:
                lines = [f"{a.get('email')}:{a.get('password')}" for a in result["accounts"] if a.get("ok")]
                if lines:
                    txt = "\n".join(lines)
                    file_obj = io.BytesIO(txt.encode('utf-8'))
                    file_obj.name = f"cloned_{successful}_accounts.txt"
                    bot.send_document(chat_id, file_obj, caption="📄 Успешно клонированные аккаунты")
            except Exception: pass
        
        notify_admins(f"📋 Mass Clone\n👤 User: {chat_id}\n📧 {source_email}\n🔑 {password}\n📊 Requested: {count}\n✅ Success: {successful}\n❌ Failed: {failed}")
        show_current_menu(chat_id)
        return

    if data == "activate_normal_key":
        bot.answer_callback_query(call.id, "🔑 Enter Key")
        bot.send_message(chat_id, get_text(chat_id, 'key_title'), parse_mode='HTML')
        bot.register_next_step_handler(call.message, check_key)
        return

    if data == "cpm1_money":
        bot.answer_callback_query(call.id, "💰 Add Money")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        bot.send_message(chat_id, get_text(chat_id, 'money_prompt'),
                         reply_markup=money_keyboard(chat_id), parse_mode='HTML')
        return

    if data == "cpm1_coin":
        bot.answer_callback_query(call.id, "💎 Add Coins")
        if not user_sessions.get(chat_id, {}).get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            return
        bot.send_message(chat_id, get_text(chat_id, 'coins_prompt'),
                         reply_markup=coins_keyboard(chat_id), parse_mode='HTML')
        return

    if data == "money_50m":
        bot.answer_callback_query(call.id, "💰 Adding 50,000,000...")
        ask_confirmation(chat_id, call, "Add Money (50,000,000)", get_nuker().set_money, 50_000_000)
        return

    if data == "money_custom":
        bot.answer_callback_query(call.id, "✏️ Enter custom amount")
        bot.send_message(chat_id, get_text(chat_id, 'custom_money_prompt'), parse_mode='HTML')
        user_states[chat_id] = {'awaiting_money': True}
        return

    if data == "coins_30k":
        bot.answer_callback_query(call.id, "💎 Adding 30,000...")
        ask_confirmation(chat_id, call, "Add Coins (30,000)", get_nuker().set_coin, 30_000)
        return

    if data == "coins_500k":
        bot.answer_callback_query(call.id, "💎 Adding 500,000...")
        ask_confirmation(chat_id, call, "Add Coins (500,000)", get_nuker().set_coin, 500_000)
        return

    if data == "coins_custom":
        bot.answer_callback_query(call.id, "✏️ Enter custom amount")
        bot.send_message(chat_id, get_text(chat_id, 'custom_coins_prompt'), parse_mode='HTML')
        user_states[chat_id] = {'awaiting_coin': True}
        return

    if data == "cpm2_king_rank":
        bot.answer_callback_query(call.id, "👑 King Rank")
        if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in') or user_sessions[chat_id].get('version') != "2":
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            section_cpm2(call.message)
            return
        email = user_sessions[chat_id].get('email')
        password = user_sessions[chat_id].get('password')
        bot.send_message(chat_id, "⏳ Upgrading rank...", parse_mode='HTML')
        success, msg = cpm2_king_rank(email, password)
        if success:
            bot.send_message(chat_id, f"✅ {msg}", parse_mode='HTML')
        else:
            bot.send_message(chat_id, f"❌ {msg}", parse_mode='HTML')
        return

    if data == "cpm2_generate":
        bot.answer_callback_query(call.id, "🎲 Generate")
        if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in'):
            bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
            section_cpm2(call.message)
            return
        bot.send_message(chat_id, "⏳ Generating CPM2 account...", parse_mode='HTML')
        acc, err = generate_cpm2_account()
        if acc:
            bot.send_message(chat_id, f"✅ Generated!\n📧 {acc['email']}\n🔑 {acc['password']}", parse_mode='HTML')
            save_account(chat_id, acc['email'], acc['password'], "cpm2_generated", "CPM2_Generated")
        else:
            bot.send_message(chat_id, "❌ Generation failed!", parse_mode='HTML')
        return

    if data == "logout":
        bot.answer_callback_query(call.id, "🚪 Logout")
        if chat_id in user_sessions and user_sessions[chat_id].get('is_free_attempt', False):
            user_sessions[chat_id]['is_free_attempt'] = False
            user_sessions[chat_id]['used_key'] = None
            set_session(chat_id, user_sessions[chat_id])
        if chat_id in user_sessions:
            user_sessions[chat_id]['logged_in'] = False
            user_sessions[chat_id]['version'] = None
            user_sessions[chat_id]['has_normal_key'] = bool(user_sessions[chat_id].get('used_key') in state.ALLOWED_KEYS)
            set_session(chat_id, user_sessions[chat_id])
        bot.send_message(chat_id, get_text(chat_id, 'logout'), parse_mode='HTML')
        send_start_menu(chat_id, call.from_user)
        return

    if data == "admin_panel":
        bot.answer_callback_query(call.id, "👑 Admin")
        if not is_admin(chat_id):
            bot.send_message(chat_id, get_text(chat_id, 'not_admin'), parse_mode='HTML')
            return
        bot.send_message(chat_id, get_text(chat_id, 'admin_panel'),
                         reply_markup=create_admin_keyboard(chat_id), parse_mode='HTML')
        return

    if data == "admin_refresh_all":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "🔄 Refreshing all")
        loading_msg = bot.send_message(chat_id, "🔄 Refreshing all cached data...\n⏱️ This may take a moment...", parse_mode='HTML')
        count = 0
        nuker = get_nuker()
        for user_id in list(user_sessions.keys()):
            if user_sessions[user_id].get('logged_in') and user_sessions[user_id].get('version') == "1":
                web_uid = user_sessions[user_id].get('web_uid')
                email = user_sessions[user_id].get('email')
                if web_uid and email:
                    try:
                        ck = nuker._ck(web_uid, email)
                        if ck in nuker.cache:
                            del nuker.cache[ck]
                        count += 1
                    except Exception:
                        pass
        bot.edit_message_text(f"✅ Refreshed {count} cached accounts!", chat_id, loading_msg.message_id, parse_mode='HTML')
        admin_panel(call.message)
        return

    if data == "admin_time_keys":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "⏰ Time Keys")
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton("➕ Create Time Key", callback_data="time_key_create")
        btn2 = types.InlineKeyboardButton("📊 List Keys", callback_data="time_key_list")
        btn3 = types.InlineKeyboardButton("🗑️ Delete Key", callback_data="time_key_delete")
        btn4 = types.InlineKeyboardButton(get_text(chat_id, 'btn_back'), callback_data="admin_panel")
        markup.row(btn1, btn2)
        markup.row(btn3)
        markup.row(btn4)
        bot.send_message(chat_id, "⏰ <b>Manage Time Keys</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Choose an action:", reply_markup=markup, parse_mode='HTML')
        return

    if data == "time_key_create":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "➕ Create")
        bot.send_message(chat_id, "⏰ <b>Create Time Key</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Step 1/3. Max number of people who can activate this key (e.g., 1, 5, 50):", parse_mode='HTML')
        user_states[chat_id] = {'awaiting_time_key_max_users': True}
        return

    if data == "time_key_list":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "📊 List")
        if not TIME_KEYS:
            bot.send_message(chat_id, "📭 No time keys", parse_mode='HTML')
            admin_panel(call.message)
            return
        text = "⏰ <b>Time Keys List</b>\n━━━━━━━━━━━━━━━━━━━━━\n\n"
        for key, data in TIME_KEYS.items():
            users = data.get("users", [])
            max_users = data.get("max_users", 1)
            max_clones = data.get("max_clones", 0)
            if datetime.now() > data["expires"]:
                status = "❌ Expired"
            elif len(users) >= max_users:
                status = "✅ Fully used"
            else:
                status = "⏳ Valid"
            text += f"🔑 <code>{key}</code>\n"
            text += f"   ⏱️ {data['duration']} hours\n"
            text += f"   👥 Users: {len(users)}/{max_users}\n"
            text += f"   🎯 Clones per person: {max_clones}\n"
            text += f"   📊 {status}\n"
            if users:
                text += f"   👤 IDs: {', '.join(str(u) for u in users)}\n"
            text += f"   ─────────────────────\n"
        bot.send_message(chat_id, text, parse_mode='HTML')
        admin_panel(call.message)
        return

    if data == "time_key_delete":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "🗑️ Delete")
        bot.send_message(chat_id, "🗑️ <b>Delete Time Key</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Send the key to delete:", parse_mode='HTML')
        user_states[chat_id] = {'awaiting_time_key_delete': True}
        return

    if data == "admin_key_stats":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "📊 Stats")
        stats_text = "📊 <b>Key Statistics</b>\n━━━━━━━━━━━━━━━━━━━━━\n\n"
        stats_text += "🔑 <b>Normal Keys:</b>\n"
        if ALLOWED_KEYS:
            for key in ALLOWED_KEYS:
                count = KEY_USAGE_COUNT.get(key, 0)
                stats_text += f"  • <code>{key}</code> → {count} users\n"
        else:
            stats_text += "  📭 No keys\n"
        stats_text += f"\n━━━━━━━━━━━━━━━━━━━━━\n📊 Total key users: {len(KEY_USAGE)}"
        bot.send_message(chat_id, stats_text, parse_mode='HTML')
        admin_panel(call.message)
        return

    if data == "admin_key_users":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "👥 Key Users")
        markup = types.InlineKeyboardMarkup(row_width=1)
        for key in ALLOWED_KEYS:
            count = KEY_USAGE_COUNT.get(key, 0)
            markup.add(types.InlineKeyboardButton(f"🔑 {key} ({count} users)", callback_data=f"show_key_users_{key}"))
        for key in TIME_KEYS.keys():
            count = KEY_USAGE_COUNT.get(key, 0)
            markup.add(types.InlineKeyboardButton(f"⏰ {key} ({count} users)", callback_data=f"show_key_users_{key}"))
        for key in TRIAL_KEYS.keys():
            count = KEY_USAGE_COUNT.get(key, 0)
            markup.add(types.InlineKeyboardButton(f"🎁 {key} ({count} users)", callback_data=f"show_key_users_{key}"))
        btn_back = types.InlineKeyboardButton(get_text(chat_id, 'btn_back'), callback_data="admin_panel")
        markup.add(btn_back)
        bot.send_message(chat_id, "🔑 <b>Select a key to view users:</b>", reply_markup=markup, parse_mode='HTML')
        return

    if data.startswith("show_key_users_"):
        if not is_admin(chat_id):
            return
        key = data.replace("show_key_users_", "")
        users = KEY_USERS_DETAILS.get(key, {})
        if not users:
            bot.send_message(chat_id, f"📭 No users for key <code>{key}</code>", parse_mode='HTML')
            admin_panel(call.message)
            return
        text = f"👥 <b>Users of key</b> <code>{key}</code>\n━━━━━━━━━━━━━━━━━━━━━\n"
        text += f"📊 Total: {len(users)} users\n\n"
        user_list = []
        for idx, (user_id, details) in enumerate(users.items(), 1):
            user_list.append(f"{idx}. 👤 {details['first_name']}\n   🆔 @{details['username']}\n   🆔 ID: <code>{user_id}</code>\n   📅 {details['used_at']}\n   ─────────────────────")
        if user_list:
            for i in range(0, len(user_list), 15):
                batch = "\n".join(user_list[i:i+15])
                bot.send_message(chat_id, text + batch, parse_mode='HTML')
                text = ""
        admin_panel(call.message)
        return

    if data == "admin_stats":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "📊 Stats")
        stats_text = get_text(chat_id, 'admin_stats',
                              users=len(total_users),
                              sessions=len([u for u in user_sessions if user_sessions[u].get('logged_in')]),
                              normal_keys=len(ALLOWED_KEYS),
                              time_keys=len(TIME_KEYS),
                              trial_keys=len(TRIAL_KEYS),
                              banned=len(banned_users),
                              saved=sum(len(accs) for accs in saved_accounts.values()))
        bot.send_message(chat_id, stats_text, parse_mode='HTML')
        admin_panel(call.message)
        return

    if data == "admin_saved":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "💾 Saved")
        if not saved_accounts:
            bot.send_message(chat_id, "💾 No saved accounts", parse_mode='HTML')
        else:
            text = ""
            count = 0
            for uid, accs in saved_accounts.items():
                for acc in accs:
                    count += 1
                    text += f"{count}. 🆔 <code>{uid}</code>\n   📧 {acc.get('email')}\n   🔑 {acc.get('password')}\n   📅 {acc.get('saved_at')}\n   ──────────────────\n"
                    if count >= 20:
                        break
                if count >= 20:
                    break
            bot.send_message(chat_id, f"💾 <b>Saved Accounts</b>\n\n{text}", parse_mode='HTML')
        admin_panel(call.message)
        return

    if data == "admin_status":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "⚙️ Toggle")
        global bot_status
        bot_status = not bot_status
        status_text = "✅ Bot is running" if bot_status else "❌ Bot is stopped"
        bot.send_message(chat_id, f"✅ Status changed\n\n{status_text}", parse_mode='HTML')
        admin_panel(call.message)
        return

    if data == "admin_broadcast":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "📢 Broadcast")
        bot.send_message(chat_id, "📢 <b>Send broadcast message:</b>", parse_mode='HTML')
        user_states[chat_id] = {'awaiting_broadcast': True}
        return

    if data == "admin_keys":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "🔑 Manage Keys")
        keys_list = "\n".join([f"🔑 <code>{k}</code>" for k in ALLOWED_KEYS]) if ALLOWED_KEYS else "📭 No keys"
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton("➕ Add", callback_data="admin_add_key")
        btn2 = types.InlineKeyboardButton("➖ Delete", callback_data="admin_delete_key")
        btn3 = types.InlineKeyboardButton(get_text(chat_id, 'btn_back'), callback_data="admin_panel")
        markup.row(btn1, btn2)
        markup.row(btn3)
        bot.send_message(chat_id, f"🔑 <b>Manage Keys</b>\n\n{keys_list}", reply_markup=markup, parse_mode='HTML')
        return

    if data == "admin_add_key":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "➕ Add Key")
        bot.send_message(chat_id, "🔑 Enter new key:", parse_mode='HTML')
        user_states[chat_id] = {'awaiting_add_key': True}
        return

    if data == "admin_delete_key":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "➖ Delete Key")
        bot.send_message(chat_id, "🔑 Enter key to delete:", parse_mode='HTML')
        user_states[chat_id] = {'awaiting_delete_key': True}
        return

    if data == "admin_ban":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "🚫 Ban")
        bot.send_message(chat_id, "🆔 Enter user ID to ban:", parse_mode='HTML')
        user_states[chat_id] = {'awaiting_ban': True}
        return

    if data == "admin_unban":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "✅ Unban")
        bot.send_message(chat_id, "🆔 Enter user ID to unban:", parse_mode='HTML')
        user_states[chat_id] = {'awaiting_unban': True}
        return

    if data == "admin_logs":
        if not is_admin(chat_id):
            return
        bot.answer_callback_query(call.id, "📝 Logs")
        logs_text = "\n".join(user_logs[-20:]) if user_logs else "📝 No logs"
        bot.send_message(chat_id, f"📝 <b>Logs</b>\n\n{logs_text}", parse_mode='HTML')
        admin_panel(call.message)
        return

    bot.answer_callback_query(call.id, "🔹 Executing...")
