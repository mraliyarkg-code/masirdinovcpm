#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Shared helpers for the Telegram handlers package."""

import html
from datetime import datetime

from telebot import types

from car_images import get_car_image_path
from config import bot, PAYMENTS_ENABLED
from entitlements import get_user_balance
from keyboards import start_keyboard
from state import (
    user_sessions,
    user_states,
    TIME_KEYS,
    TRIAL_KEYS,
    ALLOWED_KEYS,
    has_premium,
    get_user_language,
    get_nuker_instance,
)
from subscription import check_subscription, send_subscription_required
from utils import run_async, get_text

from .constants import PAYMENT_PACKAGES


def get_nuker():
    return get_nuker_instance()



def get_web_uid(telegram_id):
    return int(str(telegram_id)[:12])



def has_unlimited_clone_access(chat_id):
    """Check actual entitlements and the currently valid Normal Key.

    A saved has_normal_key flag is not authoritative: logout may clear it,
    whereas a revoked key must not keep granting unlimited cloning.

    Time Keys are NOT unlimited: they grant a fixed clone-credit amount
    instead (see use_time_key / create_time_key), which is reflected in
    get_user_balance()['total_available'] like any other paid credits.
    """
    from state import ALLOWED_KEYS as current_allowed_keys

    balance = get_user_balance(chat_id)
    used_key = user_sessions.get(chat_id, {}).get('used_key')
    return bool(
        balance['lifetime_unlimited']
        or (used_key and used_key in current_allowed_keys)
        or (balance['monthly_active'] and balance['monthly_remaining'] >= 999999)
    )


def get_credits_display(chat_id):
    bal = get_user_balance(chat_id)
    if has_unlimited_clone_access(chat_id) and not (bal["monthly_active"] and bal["monthly_remaining"] >= 999999):
        return get_text(chat_id, 'profile_credits_inf')
    
    if bal["monthly_active"] and bal["monthly_remaining"] >= 999999:
        expires = bal["monthly_expires"].strftime("%Y-%m-%d") if bal["monthly_expires"] else "?"
        line = get_text(chat_id, 'profile_credits_inf')
        line += "\n" + get_text(chat_id, 'profile_credits_breakdown_monthly', monthly="∞", expires=expires)
        return line
    
    total = bal["total_available"]
    result = get_text(chat_id, 'profile_credits_total', total=total)
    
    breakdown = []
    if bal["monthly_active"] and bal["monthly_remaining"] > 0:
        expires = bal["monthly_expires"].strftime("%Y-%m-%d") if bal["monthly_expires"] else "?"
        breakdown.append(get_text(chat_id, 'profile_credits_breakdown_monthly', monthly=bal["monthly_remaining"], expires=expires))
    if bal["paid_attempts"] > 0:
        breakdown.append(get_text(chat_id, 'profile_credits_breakdown_paid', paid=bal["paid_attempts"]))
    if bal["free_available"] > 0:
        breakdown.append(get_text(chat_id, 'profile_credits_breakdown_free', free=bal["free_available"]))
    
    if breakdown:
        result += "\n" + "\n".join(breakdown)
        
    if bal["free_available"] < 2 and bal["free_time_to_next"] > 0:
        hours = bal["free_time_to_next"] // 3600
        minutes = (bal["free_time_to_next"] % 3600) // 60
        result += "\n" + get_text(chat_id, 'profile_credits_next_free', time=f"{hours}h {minutes}m")
    
    return result



def _inject_credits_into_dashboard(dashboard_text, chat_id, role):
    credits_line = get_credits_display(chat_id)
    return dashboard_text.replace(
        f"🎖 Роль: {role}\n",
        f"🎖 Роль: {role}\n{credits_line}\n"
    )



def is_key_valid(chat_id, key):
    if not key:
        return False
    if key in ALLOWED_KEYS:
        return True
    if key in TIME_KEYS:
        key_data = TIME_KEYS[key]
        if datetime.now() > key_data["expires"]:
            return False
        users = key_data.get("users", [])
        max_users = key_data.get("max_users", 1)
        if chat_id not in users and len(users) >= max_users:
            return False
        return True
    if key in TRIAL_KEYS:
        trial_data = TRIAL_KEYS[key]
        if datetime.now() > trial_data["expires"]:
            return False
        if trial_data.get("used") and trial_data.get("user_id") != chat_id:
            return False
        return True
    return False



def has_access(chat_id):
    stored_key = user_sessions.get(chat_id, {}).get('used_key')
    if stored_key and is_key_valid(chat_id, stored_key):
        return True
    if has_premium(chat_id):
        return True
    if user_sessions.get(chat_id, {}).get('is_free_functions', False):
        return True
    if user_sessions.get(chat_id, {}).get('is_free_attempt', False):
        return True
    return False



def ensure_access(chat_id) -> bool:
    ok, err = check_subscription(chat_id)
    if not ok:
        send_subscription_required(chat_id, error=err)
        return False

    if not PAYMENTS_ENABLED:
        return True

    if has_access(chat_id):
        return True
        
    bot.send_message(
        chat_id, 
        get_text(chat_id, 'no_access'), 
        reply_markup=start_keyboard(chat_id), 
        parse_mode='HTML'
    )
    return False



def send_payment_invoice(chat_id, package_key):
    pkg = PAYMENT_PACKAGES.get(package_key)
    if not pkg:
        bot.send_message(chat_id, "❌ Invalid package", parse_mode='HTML')
        return
    
    lang = get_user_language(chat_id)
    name = pkg["name_ru"] if lang == 'ru' else pkg["name_en"]
    
    try:
        bot.send_invoice(
            chat_id=chat_id,
            title=f"CPM Clone Credits — {name}",
            description=f"Покупка пакета: {name}" if lang == 'ru' else f"Package: {name}",
            invoice_payload=package_key,
            provider_token="",
            currency="XTR",
            prices=[types.LabeledPrice(label=name, amount=pkg["stars"])],
            start_parameter="cpm_credits",
            need_name=False,
            need_phone_number=False,
            need_email=False
        )
    except Exception as e:
        bot.send_message(chat_id, f"❌ Failed to create invoice: {e}", parse_mode='HTML')



def execute_cpm1(chat_id, call, feature_name, feature_func, *args):
    from .menus import section_cpm1, show_current_menu

    web_uid = get_web_uid(chat_id)
    if chat_id not in user_sessions or not user_sessions[chat_id].get('logged_in') or user_sessions[chat_id].get('version') != "1":
        bot.send_message(chat_id, get_text(chat_id, 'must_login'), parse_mode='HTML')
        section_cpm1(call.message)
        return

    progress_msg = None
    if feature_name == "Unlock All Cars":
        progress_msg = bot.send_message(chat_id, "⏳ Starting car unlock...\n⏱️ Please wait...", parse_mode='HTML')
        def progress_callback(current, total, success, fail):
            try:
                percent = int((current / total) * 100) if total > 0 else 0
                bar = "█" * int(percent / 5) + "░" * (20 - int(percent / 5))
                text = get_text(chat_id, 'unlocking_cars_progress',
                               current=current, total=total, bar=bar,
                               percent=percent, success=success, fail=fail)
                bot.edit_message_text(text, chat_id, progress_msg.message_id, parse_mode='HTML')
            except Exception as e:
                print(f"Progress update error: {e}")
        result = run_async(feature_func(web_uid, progress_callback))
    else:
        result = run_async(feature_func(web_uid, *args))

    if result and result.get("ok"):
        msg = result.get('message', 'Done')
        bot.send_message(chat_id, get_text(chat_id, 'action_completed',
                                          feature_name=feature_name,
                                          message=html.escape(msg)), parse_mode='HTML')
        if feature_name in ["Unlock All Cars", "Ultimate Unlock"]:
            run_async(get_nuker().load(web_uid, force=True))
        show_current_menu(chat_id, force_refresh=True)
    else:
        error_msg = result.get('message', 'Unknown error') if result else 'No response'
        bot.send_message(chat_id, get_text(chat_id, 'action_failed',
                                          feature_name=feature_name,
                                          message=html.escape(error_msg)), parse_mode='HTML')
        show_current_menu(chat_id, force_refresh=True)



def ask_confirmation(chat_id, call, feature_name, feature_func, *args):
    markup = types.InlineKeyboardMarkup(row_width=2)
    confirm_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_confirm'), callback_data=f"confirm_{call.data}")
    cancel_btn = types.InlineKeyboardButton(get_text(chat_id, 'btn_cancel'), callback_data=f"cancel_{call.data}")
    markup.row(confirm_btn, cancel_btn)
    bot.send_message(chat_id, get_text(chat_id, 'confirm_action', feature_name=feature_name),
                    reply_markup=markup, parse_mode='HTML')
    user_states[chat_id] = {
        'pending_action': {
            'feature_name': feature_name,
            'feature_func': feature_func,
            'args': args,
            'call': call,
            'message_id': call.message.message_id
        }
    }



def send_car_preview(chat_id, message_id, car_id, text, reply_markup):
    """Show car photo with selection buttons, or a text fallback."""
    photo_path = get_car_image_path(car_id)
    if photo_path:
        try:
            bot.delete_message(chat_id, message_id)
        except Exception:
            pass

        with open(photo_path, 'rb') as photo:
            bot.send_photo(
                chat_id,
                photo,
                caption=text,
                reply_markup=reply_markup,
                parse_mode='HTML',
            )
    else:
        fallback_text = text + "\n\n" + get_text(chat_id, 'no_photo')
        try:
            bot.edit_message_text(
                fallback_text,
                chat_id,
                message_id,
                reply_markup=reply_markup,
                parse_mode='HTML',
            )
        except Exception:
            bot.send_message(
                chat_id,
                fallback_text,
                reply_markup=reply_markup,
                parse_mode='HTML',
            )
