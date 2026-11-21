#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply purchase-button visibility changes to the user's original keyboards.py.
Run from the project root: python apply_key_ui_to_keyboards.py
Makes a .bak backup and applies replacements only to recognized source blocks.
"""
from pathlib import Path
import shutil

path = Path('keyboards.py')
if not path.is_file():
    raise SystemExit('keyboards.py not found; run in the project root')
src = path.read_text(encoding='utf-8')

helper = '''\n\ndef is_normal_key_active(chat_id):\n    """Always re-check the actual key list, not the cached has_normal_key flag."""\n    import state\n    if chat_id is None:\n        return False\n    key = state.user_sessions.get(chat_id, {}).get('used_key')\n    return bool(key and key in state.ALLOWED_KEYS)\n\n'''
if 'def is_normal_key_active(' not in src:
    marker = 'def start_keyboard(chat_id=None):'
    if marker not in src:
        raise SystemExit('Unknown keyboards.py layout: start_keyboard missing')
    src = src.replace(marker, helper + marker, 1)

# Only hide purchase UI when the normal key is *currently* valid.
# Keep other menu functions and key-activation UI intact.
changes = [
    ('if PAYMENTS_ENABLED:\n\n        btn1 = types.InlineKeyboardButton',
     'if PAYMENTS_ENABLED and not is_normal_key_active(chat_id):\n\n        btn1 = types.InlineKeyboardButton'),
    ('if not (stored_key and stored_key in ALLOWED_KEYS):',
     'if not is_normal_key_active(chat_id):'),
    ('markup.row(btn_buy)\n\n    btn_lang =',
     'if PAYMENTS_ENABLED and not is_normal_key_active(chat_id):\n        markup.row(btn_buy)\n\n    btn_lang ='),
    ('markup.row(btn_buy_credits)\n\n    markup.row(btn_bulk)',
     'if PAYMENTS_ENABLED and not is_normal_key_active(chat_id):\n        markup.row(btn_buy_credits)\n\n    markup.row(btn_bulk)'),
]
for old, new in changes:
    if new in src:
        continue
    if src.count(old) != 1:
        raise SystemExit(f'Unknown keyboards.py layout; expected one occurrence of: {old[:75]!r}; no files written')
    src = src.replace(old, new, 1)

# The start keyboard's original `else` was associated with PAYMENTS_ENABLED.
# With the additional key condition it must NOT show the free-access button
# for a user with an active Normal Key.
start_begin = src.index('def start_keyboard(chat_id=None):')
start_end = src.index('def language_keyboard():', start_begin)
start_part = src[start_begin:start_end]
old_else = "    else:\n\n        btn_activate = types.InlineKeyboardButton("
new_else = "    elif not PAYMENTS_ENABLED:\n\n        btn_activate = types.InlineKeyboardButton("
if old_else in start_part:
    start_part = start_part.replace(old_else, new_else, 1)
elif new_else not in start_part:
    raise SystemExit('Unknown start_keyboard conditional; no files written')
src = src[:start_begin] + start_part + src[start_end:]

compile(src, str(path), 'exec')
if path.read_text(encoding='utf-8') != src:
    shutil.copy2(path, path.with_name(path.name + '.bak'))
    path.write_text(src, encoding='utf-8')
print('OK: purchase buttons depend on current Normal Key validity; backup: keyboards.py.bak')
