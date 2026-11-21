#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from telebot import types
# ★ Добавлены ALLOWED_KEYS и user_sessions для проверки ключа
from state import FREE_ATTEMPT_USED, get_user_language, ALLOWED_KEYS, user_sessions
from cars_data import get_car_name, get_all_car_ids
from localization import get_text
from config import PAYMENTS_ENABLED, REQUIRED_CHAT_URL


# ------------------- ГЛАВНАЯ СТАРТОВАЯ КЛАВИАТУРА -----------------
def start_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)

    if PAYMENTS_ENABLED:
        btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_keys'), callback_data="keys_section")
        btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_plan'), callback_data="buy_plan_section")
        markup.row(btn1, btn2)

        btn_free_func = types.InlineKeyboardButton(get_text(lang, 'btn_free_functions'), callback_data="free_functions")
        markup.row(btn_free_func)

        if chat_id is None or not FREE_ATTEMPT_USED.get(chat_id, False):
            btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_free_attempt'), callback_data="free_attempt")
            markup.row(btn3)
    else:
        btn_activate = types.InlineKeyboardButton(
            get_text(lang, 'btn_activate_free_trial'),
            callback_data="activate_free_access"
        )
        markup.row(btn_activate)

    btn_lang = types.InlineKeyboardButton(
        "🌍 " + get_text(lang, 'btn_change_language'),
        callback_data="change_language"
    )
    markup.row(btn_lang)

    return markup


def language_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_ru = types.InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")
    btn_en = types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")
    markup.row(btn_ru, btn_en)
    return markup


def subscription_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    if REQUIRED_CHAT_URL:
        markup.add(types.InlineKeyboardButton(
            get_text(lang, 'btn_subscribe_group'),
            url=REQUIRED_CHAT_URL
        ))
    markup.add(types.InlineKeyboardButton(
        get_text(lang, 'btn_check_subscription'),
        callback_data="check_subscription"
    ))
    return markup


# ------------------- Keys (только когда PAYMENTS_ENABLED=True) -------------------
def keys_sub_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_normal_key'), callback_data="normal_key")
    btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_time_key'), callback_data="time_key")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="back_to_start")
    markup.row(btn1)
    markup.row(btn2)
    markup.row(btn3)
    return markup


def buy_plan_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_5_attempts'), callback_data="buy_credits_5")
    btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_10_attempts'), callback_data="buy_credits_10")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_40_attempts'), callback_data="buy_credits_40")
    btn4 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_100_attempts'), callback_data="buy_credits_100")
    
    btn_monthly = types.InlineKeyboardButton(get_text(lang, 'btn_monthly_plans'), callback_data="buy_monthly_plans_menu")
    btn7 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_monthly_inf'), callback_data="buy_credits_minf")
    btn8 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_lifetime_inf'), callback_data="buy_credits_linf")
    
    btn_contact = types.InlineKeyboardButton(get_text(lang, 'btn_contact_owner'), callback_data="contact_owner")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="buy_plan_back") 
    
    markup.row(btn1, btn2)
    markup.row(btn3, btn4)
    markup.row(btn_monthly)
    markup.row(btn7)
    markup.row(btn8)
    markup.row(btn_contact)
    markup.row(btn_back)
    return markup


def monthly_plans_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn100 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_monthly_100'), callback_data="buy_credits_m100")
    btn200 = types.InlineKeyboardButton(get_text(lang, 'btn_buy_monthly_200'), callback_data="buy_credits_m200")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="buy_plan_section")
    
    markup.row(btn100)
    markup.row(btn200)
    markup.row(btn_back)
    return markup


def create_free_functions_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_cpm1 = types.InlineKeyboardButton("📱 CPM1", callback_data="free_functions_cpm1")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back_to_menu'), callback_data="back_to_main_menu")
    markup.row(btn_cpm1)
    markup.row(btn_back)
    return markup


def create_free_functions_cpm1_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_login = types.InlineKeyboardButton(get_text(lang, 'btn_login_existing'), callback_data="free_functions_login")
    btn_register = types.InlineKeyboardButton(get_text(lang, 'btn_register_new'), callback_data="free_functions_register")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="back_to_free_functions")
    markup.row(btn_login)
    markup.row(btn_register)
    markup.row(btn_back)
    return markup


def create_free_functions_dashboard_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_economy = types.InlineKeyboardButton(get_text(lang, 'btn_economy'), callback_data="free_functions_economy")
    btn_refresh = types.InlineKeyboardButton(get_text(lang, 'btn_refresh'), callback_data="free_functions_refresh")
    btn_logout = types.InlineKeyboardButton(get_text(lang, 'btn_logout'), callback_data="free_functions_logout")
    markup.row(btn_economy)
    markup.row(btn_refresh, btn_logout)
    return markup


def create_free_functions_economy_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_money = types.InlineKeyboardButton(get_text(lang, 'btn_add_money'), callback_data="free_functions_money")
    btn_coins = types.InlineKeyboardButton(get_text(lang, 'btn_add_coins'), callback_data="free_functions_coins")
    btn_rank = types.InlineKeyboardButton(get_text(lang, 'btn_king_rank'), callback_data="free_functions_rank")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="free_functions_back_to_dashboard")
    markup.row(btn_money, btn_coins)
    markup.row(btn_rank)
    markup.row(btn_back)
    return markup


def create_free_attempt_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_cpm1 = types.InlineKeyboardButton("📱 CPM1", callback_data="free_cpm1")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back_to_menu'), callback_data="back_to_main_menu")
    markup.row(btn_cpm1)
    markup.row(btn_back)
    return markup


def create_free_cpm1_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_login = types.InlineKeyboardButton(get_text(lang, 'btn_login_existing'), callback_data="free_cpm1_login")
    btn_register = types.InlineKeyboardButton(get_text(lang, 'btn_register_new'), callback_data="free_cpm1_register")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="back_to_free_attempt")
    markup.row(btn_login)
    markup.row(btn_register)
    markup.row(btn_back)
    return markup


def create_free_cpm1_dashboard_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_account = types.InlineKeyboardButton(get_text(lang, 'btn_account'), callback_data="free_cpm1_section_account")
    btn_economy = types.InlineKeyboardButton(get_text(lang, 'btn_economy'), callback_data="free_cpm1_section_economy")
    btn_vehicles = types.InlineKeyboardButton(get_text(lang, 'btn_vehicles'), callback_data="free_cpm1_section_vehicles")
    btn_unlocks = types.InlineKeyboardButton(get_text(lang, 'btn_unlocks'), callback_data="free_cpm1_section_unlocks")
    btn_refresh = types.InlineKeyboardButton(get_text(lang, 'btn_refresh'), callback_data="free_cpm1_refresh")
    btn_logout = types.InlineKeyboardButton(get_text(lang, 'btn_logout'), callback_data="free_cpm1_logout")
    btn_contact = types.InlineKeyboardButton(get_text(lang, 'btn_contact_owner'), callback_data="contact_owner")
    markup.row(btn_account, btn_economy)
    markup.row(btn_vehicles, btn_unlocks)
    markup.row(btn_refresh, btn_logout)
    markup.row(btn_contact)
    return markup


def create_free_cpm1_economy_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_money = types.InlineKeyboardButton(get_text(lang, 'btn_add_money'), callback_data="free_cpm1_money")
    btn_coins = types.InlineKeyboardButton(get_text(lang, 'btn_add_coins'), callback_data="free_cpm1_coins")
    btn_rank = types.InlineKeyboardButton(get_text(lang, 'btn_king_rank'), callback_data="free_cpm1_rank")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="free_cpm1_back_to_dashboard")
    markup.row(btn_money, btn_coins)
    markup.row(btn_rank)
    markup.row(btn_back)
    return markup


def create_cpm1_login_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_login_existing'), callback_data="cpm1_login_existing")
    btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_register_new'), callback_data="cpm1_register_new")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="back_main")
    markup.row(btn1)
    markup.row(btn2)
    markup.row(btn3)
    return markup


def money_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_50m'), callback_data="money_50m")
    btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_custom'), callback_data="money_custom")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="cpm1_back_main")
    markup.row(btn1, btn2)
    markup.row(btn3)
    return markup


def coins_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_30k'), callback_data="coins_30k")
    btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_500k'), callback_data="coins_500k")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_custom'), callback_data="coins_custom")
    btn4 = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="cpm1_back_main")
    markup.row(btn1, btn2)
    markup.row(btn3)
    markup.row(btn4)
    return markup


def get_cars_page_keyboard(page=0, per_page=10, chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    car_ids = get_all_car_ids()
    total_pages = (len(car_ids) + per_page - 1) // per_page or 1
    if page >= total_pages:
        page = total_pages - 1
    if page < 0:
        page = 0
    start = page * per_page
    end = min(start + per_page, len(car_ids))
    current_cars = car_ids[start:end]

    markup = types.InlineKeyboardMarkup(row_width=1)
    for cid in current_cars:
        name = get_car_name(cid, lang)
        markup.add(types.InlineKeyboardButton(f"{cid} - {name}", callback_data=f"unlock_car_select_{cid}_{page}"))

    nav_buttons = []
    if page > 0:
        nav_buttons.append(types.InlineKeyboardButton(get_text(lang, 'btn_prev'), callback_data=f"unlock_car_page_{page-1}"))
    if page < total_pages - 1:
        nav_buttons.append(types.InlineKeyboardButton(get_text(lang, 'btn_next'), callback_data=f"unlock_car_page_{page+1}"))
    if nav_buttons:
        markup.row(*nav_buttons)
    markup.add(types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="cpm1_back_main"))
    return markup, page, total_pages, start + 1, end


def get_vinyl_cars_page_keyboard(owned_car_ids, page=0, per_page=10, chat_id=None, is_source=True):
    lang = get_user_language(chat_id) if chat_id else 'en'
    car_ids = sorted(list(owned_car_ids))
    total_pages = (len(car_ids) + per_page - 1) // per_page or 1
    if page >= total_pages: page = total_pages - 1
    if page < 0: page = 0

    start = page * per_page
    end = min(start + per_page, len(car_ids))
    current_cars = car_ids[start:end]

    markup = types.InlineKeyboardMarkup(row_width=1)
    for cid in current_cars:
        name = get_car_name(cid, lang)
        prefix = "src" if is_source else "tgt"
        markup.add(types.InlineKeyboardButton(f"{cid} - {name}", callback_data=f"vinyl_{prefix}_{cid}_{page}"))

    nav_buttons = []
    if page > 0:
        nav_buttons.append(types.InlineKeyboardButton(get_text(lang, 'btn_prev'), callback_data=f"vinyl_page_{'src' if is_source else 'tgt'}_{page-1}"))
    if page < total_pages - 1:
        nav_buttons.append(types.InlineKeyboardButton(get_text(lang, 'btn_next'), callback_data=f"vinyl_page_{'src' if is_source else 'tgt'}_{page+1}"))
    if nav_buttons:
        markup.row(*nav_buttons)

    markup.add(types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="cpm1_section_vehicles"))
    return markup, page, total_pages, start + 1, end


def create_main_keyboard(chat_id):
    from utils import is_admin
    
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton("📱 CPM1", callback_data="section_cpm1")
    btn2 = types.InlineKeyboardButton("🎮 CPM2", callback_data="section_cpm2")
    
    # Кнопка активации ключа (скрывается, если ключ уже активен)
    stored_key = user_sessions.get(chat_id, {}).get('used_key')
    if not (stored_key and stored_key in ALLOWED_KEYS):
        btn_key = types.InlineKeyboardButton(get_text(lang, 'btn_normal_key_main'), callback_data="activate_normal_key")
        markup.row(btn_key)
    
    if is_admin(chat_id):
        btn_admin = types.InlineKeyboardButton(get_text(lang, 'btn_admin'), callback_data="admin_panel")
        markup.row(btn_admin)
        
    markup.row(btn1, btn2)
    
    # ★ ДОБАВЛЕНА КНОПКА ПОКУПКИ ПЛАНА
    btn_buy = types.InlineKeyboardButton(get_text(lang, 'btn_buy_plan'), callback_data="buy_plan_section")
    markup.row(btn_buy)
    
    btn_lang = types.InlineKeyboardButton("🌍 " + get_text(lang, 'btn_change_language'), callback_data="change_language_menu")
    markup.row(btn_lang)
    return markup


def create_cpm1_main_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_account = types.InlineKeyboardButton(get_text(lang, 'btn_account'), callback_data="cpm1_section_account")
    btn_economy = types.InlineKeyboardButton(get_text(lang, 'btn_economy'), callback_data="cpm1_section_economy")
    btn_refresh = types.InlineKeyboardButton(get_text(lang, 'btn_refresh'), callback_data="refresh_account")
    btn_vehicles = types.InlineKeyboardButton(get_text(lang, 'btn_vehicles'), callback_data="cpm1_section_vehicles")
    btn_unlocks = types.InlineKeyboardButton(get_text(lang, 'btn_unlocks'), callback_data="cpm1_section_unlocks")
    btn_logout = types.InlineKeyboardButton(get_text(lang, 'btn_logout'), callback_data="logout_cpm1")
    btn_contact = types.InlineKeyboardButton(get_text(lang, 'btn_contact_owner'), callback_data="contact_owner")
    markup.row(btn_account, btn_economy)
    markup.row(btn_vehicles, btn_unlocks)
    markup.row(btn_refresh, btn_logout)
    markup.row(btn_contact)
    return markup


def create_cpm1_account_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_email = types.InlineKeyboardButton(get_text(lang, 'btn_change_email'), callback_data="cpm1_change_email")
    btn_pass = types.InlineKeyboardButton(get_text(lang, 'btn_change_pass'), callback_data="cpm1_change_pass")
    btn_id = types.InlineKeyboardButton(get_text(lang, 'btn_change_id'), callback_data="cpm1_change_id")
    btn_fix = types.InlineKeyboardButton(get_text(lang, 'btn_fix_account'), callback_data="cpm1_fix")
    
    btn_buy_credits = types.InlineKeyboardButton(get_text(lang, 'btn_buy_plan'), callback_data="buy_plan_section")
    btn_bulk = types.InlineKeyboardButton(get_text(lang, 'btn_bulk_clone'), callback_data="cpm1_bulk_clone")
    btn_back = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="cpm1_back_main")
    
    markup.row(btn_email, btn_pass)
    markup.row(btn_id, btn_fix)
    markup.row(btn_buy_credits)
    markup.row(btn_bulk)
    markup.row(btn_back)
    return markup


def create_cpm1_vehicles_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        (get_text(lang, 'btn_unlock_all_cars'), "cpm1_unlock_all_cars"),
        (get_text(lang, 'btn_unlock_car'), "cpm1_unlock_specific_car"),
        (get_text(lang, 'btn_transfer_vinyl'), "cpm1_vinyl_start"),      # ★ ВЕРНУЛИ ВИНИЛЫ
        (get_text(lang, 'btn_back'), "cpm1_back_main"),
    ]
    for text, callback in buttons:
        markup.add(types.InlineKeyboardButton(text, callback_data=callback))
    return markup


def create_cpm1_economy_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        (get_text(lang, 'btn_add_money'), "cpm1_money"),
        (get_text(lang, 'btn_add_coins'), "cpm1_coin"),
        (get_text(lang, 'btn_king_rank'), "cpm1_rank_advanced"),
        (get_text(lang, 'btn_back'), "cpm1_back_main"),
    ]
    for text, callback in buttons:
        markup.add(types.InlineKeyboardButton(text, callback_data=callback))
    return markup


def create_cpm1_unlocks_keyboard(chat_id=None):
    lang = get_user_language(chat_id) if chat_id else 'en'
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        (get_text(lang, 'btn_w16'), "cpm1_w16"),
        (get_text(lang, 'btn_horns'), "cpm1_horns"),
        (get_text(lang, 'btn_smoke'), "cpm1_smoke"),
        (get_text(lang, 'btn_animations'), "cpm1_unlock_animations"),
        (get_text(lang, 'btn_wheels'), "cpm1_unlock_wheels"),
        (get_text(lang, 'btn_houses'), "cpm1_unlock_houses"),
        (get_text(lang, 'btn_complete_levels'), "cpm1_complete_levels"),
        (get_text(lang, 'btn_ultimate'), "cpm1_ultimate"),
    ]
    for i in range(0, len(buttons), 2):
        if i + 1 < len(buttons):
            markup.add(
                types.InlineKeyboardButton(buttons[i][0], callback_data=buttons[i][1]),
                types.InlineKeyboardButton(buttons[i+1][0], callback_data=buttons[i+1][1])
            )
        else:
            markup.add(types.InlineKeyboardButton(buttons[i][0], callback_data=buttons[i][1]))
    markup.add(types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="cpm1_back_main"))
    return markup


def create_cpm2_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn1 = types.InlineKeyboardButton("👑 King Rank CPM2", callback_data="cpm2_king_rank")
    btn2 = types.InlineKeyboardButton("🎲 Generate Account", callback_data="cpm2_generate")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="back_main")
    markup.row(btn1)
    markup.row(btn2)
    markup.row(btn3)
    return markup


def create_unlock_cars_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton("🖐️ Manual Injection", callback_data="unlock_manual")
    btn2 = types.InlineKeyboardButton("🤖 Auto Injection (1-270)", callback_data="unlock_auto")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="back_cpm1")
    markup.row(btn1, btn2)
    markup.row(btn3)
    return markup


def create_unlock_auto_confirm_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_confirm'), callback_data="unlock_auto_confirm")
    btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_cancel'), callback_data="unlock_auto_cancel")
    markup.row(btn1, btn2)
    return markup


def create_admin_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton(get_text(lang, 'btn_admin_stats'), callback_data="admin_stats")
    btn2 = types.InlineKeyboardButton(get_text(lang, 'btn_broadcast'), callback_data="admin_broadcast")
    btn3 = types.InlineKeyboardButton(get_text(lang, 'btn_manage_keys'), callback_data="admin_keys")
    btn4 = types.InlineKeyboardButton(get_text(lang, 'btn_time_keys'), callback_data="admin_time_keys")
    btn5 = types.InlineKeyboardButton(get_text(lang, 'btn_key_stats'), callback_data="admin_key_stats")
    btn6 = types.InlineKeyboardButton(get_text(lang, 'btn_key_users'), callback_data="admin_key_users")
    btn7 = types.InlineKeyboardButton(get_text(lang, 'btn_refresh_all'), callback_data="admin_refresh_all")
    btn8 = types.InlineKeyboardButton(get_text(lang, 'btn_ban'), callback_data="admin_ban")
    btn9 = types.InlineKeyboardButton(get_text(lang, 'btn_unban'), callback_data="admin_unban")
    btn10 = types.InlineKeyboardButton(get_text(lang, 'btn_logs'), callback_data="admin_logs")
    btn11 = types.InlineKeyboardButton(get_text(lang, 'btn_saved'), callback_data="admin_saved")
    btn12 = types.InlineKeyboardButton(get_text(lang, 'btn_toggle'), callback_data="admin_status")
    btn13 = types.InlineKeyboardButton(get_text(lang, 'btn_back'), callback_data="back_main")
    markup.row(btn1, btn2)
    markup.row(btn3, btn4)
    markup.row(btn5, btn6)
    markup.row(btn7, btn8)
    markup.row(btn9, btn10)
    markup.row(btn11, btn12)
    markup.row(btn13)
    return markup

def confirm_mass_clone_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_yes = types.InlineKeyboardButton(get_text(lang, 'btn_yes'), callback_data="mass_clone_yes")
    btn_no = types.InlineKeyboardButton(get_text(lang, 'btn_no'), callback_data="cpm1_section_account")
    markup.row(btn_yes)
    markup.row(btn_no)
    return markup

def mass_clone_input_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_cancel = types.InlineKeyboardButton(get_text(lang, 'btn_cancel_action'), callback_data="cpm1_section_account")
    markup.row(btn_cancel)
    return markup

def mass_clone_data_confirm_keyboard(chat_id):
    lang = get_user_language(chat_id)
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_confirm = types.InlineKeyboardButton(get_text(lang, 'btn_confirm_start'), callback_data="mass_clone_run")
    btn_change = types.InlineKeyboardButton(get_text(lang, 'btn_change_data'), callback_data="mass_clone_change")
    btn_cancel = types.InlineKeyboardButton(get_text(lang, 'btn_cancel_action'), callback_data="cpm1_section_account")
    markup.row(btn_confirm)
    markup.row(btn_change)
    markup.row(btn_cancel)
    return markup

