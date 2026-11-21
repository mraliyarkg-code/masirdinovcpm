#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Проверка подписки на обязательную Telegram-группу.
Источник истины — актуальный запрос getChatMember к Telegram Bot API.
НЕ доверяем сохранённым флагам и нажатиям кнопок.
"""

import logging
from typing import Optional, Tuple

from telebot import types
from telebot.apihelper import ApiTelegramException

from config import (
    bot, REQUIRED_CHAT_ID, REQUIRED_CHAT_URL, REQUIRED_CHAT_NAME
)
from localization import get_text
from state import get_user_language

logger = logging.getLogger(__name__)

# Статусы Telegram, которые считаем подпиской
SUBSCRIBED_STATUSES = {"creator", "administrator", "member"}


def check_subscription(user_id: int) -> Tuple[bool, Optional[str]]:
    """
    Проверяет, подписан ли пользователь на REQUIRED_CHAT_ID.
    
    Возвращает:
        (True, None)              — подписан
        (False, None)             — не подписан (проверка прошла успешно)
        (False, "error_message")  — ошибка при проверке (нужно показать пользователю)
    """
    if not REQUIRED_CHAT_ID:
        logger.error("REQUIRED_CHAT_ID не настроен в config.py/.env")
        return False, "config_error"
    
    try:
        member = bot.get_chat_member(chat_id=REQUIRED_CHAT_ID, user_id=user_id)
        status = getattr(member, "status", None)
        
        if status in SUBSCRIBED_STATUSES:
            return True, None
        
        # "restricted" может быть как подписан, так и нет
        if status == "restricted":
            is_member = getattr(member, "is_member", False)
            if is_member:
                return True, None
            return False, None
        
        # "left", "kicked" и прочие — не подписан
        return False, None
    
    except ApiTelegramException as e:
        err = str(e).lower()
        logger.warning(f"getChatMember error for user {user_id}: {e}")
        # Пользователь не найден в чате — не подписан
        if "user not found" in err or "participant" in err:
            return False, None
        # Бот не админ или чат недоступен
        if "chat not found" in err or "not enough rights" in err:
            return False, "bot_rights_error"
        return False, "api_error"
    except Exception as e:
        logger.exception(f"Неожиданная ошибка при проверке подписки: {e}")
        return False, "api_error"


def send_subscription_required(chat_id: int, error: Optional[str] = None):
    """
    Отправляет сообщение с требованием подписаться + кнопки.
    """
    lang = get_user_language(chat_id)
    
    if error == "bot_rights_error":
        text = get_text(lang, 'sub_bot_rights_error')
        bot.send_message(chat_id, text, parse_mode='HTML')
        return
    
    if error == "api_error":
        text = get_text(lang, 'sub_api_error')
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton(
            get_text(lang, 'btn_check_subscription'),
            callback_data="check_subscription"
        ))
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')
        return
    
    # Стандартный сценарий: не подписан
    text = get_text(lang, 'sub_required', chat_name=REQUIRED_CHAT_NAME)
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
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode='HTML')


def is_user_allowed(user_id: int) -> bool:
    """
    Быстрая проверка: может ли пользователь пользоваться функциями.
    Используется во всех защищённых местах.
    """
    ok, err = check_subscription(user_id)
    return ok