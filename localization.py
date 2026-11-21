#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Localization system for the bot.
Supports Russian and English languages.
"""

TEXTS = {
    'ru': {
        # Стартовое меню
        'welcome': """╔════════════════════════╗
             ⚙️ CPM ИНСТРУМЕНТ ⚙️
╚════════════════════════╝

Привет, <b>{first_name}</b> 👋

Здесь ты найдёшь полезные инструменты
для комфортной игры в CPM.

⚡ Быстрый доступ
🛠️ Удобные инструменты
🎯 Всё в одном месте

━━━━━━━━━━━━━━━━━━━━━
👇 Выберите, что вам нужно""",

        'choose_language': "🌍 <b>Выберите язык / Choose language:</b>",
        'language_changed': "✅ Язык изменён на Русский!",

        # Кнопки
        'btn_keys': "🔑 Ключи",
        'btn_buy_plan': "🛒 Купить план",
        'btn_free_attempt': "🎁 Бесплатная попытка (1x)",
        'btn_free_functions': "🎁 Бесплатные функции",
        'btn_back': "🔙 Назад",
        'btn_back_to_menu': "🔙 В меню",
        'btn_contact_owner': "📞 Связаться с владельцем",
        'btn_normal_key': "🔑 Обычный ключ",
        'btn_time_key': "⏰ Временной ключ",
        'btn_buy_1d': "⭐️ 1 день — 50 звёзд",
        'btn_buy_1m': "⭐️ 1 месяц — 500 звёзд",
        'btn_change_language': "Сменить язык",

        # Сообщения
        'no_access': "❌ Нет действительного ключа или премиум-доступа! Купите план в /start.",
        'banned': "🚫 Вы забанены!",
        'not_admin': "❌ <b>Только для админов!</b>",
        'admin_panel': "👑 <b>Панель администратора</b>",
        'logout': "🚪 <b>Вы вышли из системы</b>",
        'logged_out_cpm1': "🚪 Вы вышли из CPM1",

        # Ключи
        'key_title': "🔑 <b>Введите ключ активации:</b>",
        'key_success': "✅ <b>Активировано!</b>",
        'wrong_key': "❌ Неверный ключ!",
        'key_expired': "❌ Ключ истёк!",
        'key_used': "❌ Ключ уже использован!",
        'time_key_title': "⏰ <b>Введите временной ключ:</b>",
        'time_key_activated': "✅ Ключ активирован!\n⏱️ Действует {hours} часов\n📅 Истекает: {expires}",

        # Покупка плана
        'buy_plan_text': """🛠️ CPM ИНСТРУМЕНТ

Вам нужен неограниченный доступ или баланс для использования сервисов бота.

<b>Связаться с владельцем</b>""",

        'contact_owner_text': """📞 <b>Связаться с владельцем</b>
━━━━━━━━━━━━━━━━━━━━━
👤 Владелец: @shamsiddin_m1
📢 Канал: @epstain_cars
━━━━━━━━━━━━━━━━━━━━━
Для поддержки, проблем или индивидуальных планов.""",

        'payment_success': """✅ **Оплата прошла успешно!**
━━━━━━━━━━━━━━━━━━━━━
🎉 У вас теперь полный доступ до:
<code>{expires}</code>
━━━━━━━━━━━━━━━━━━━━━
Используйте /menu для начала.""",

        # CPM1 секции
        'cpm1_access': "🔐 <b>Доступ к CPM1</b>\n━━━━━━━━━━━━━━━━━━━━━\nВыберите опцию ниже:",
        'btn_login_existing': "🔑 Войти в существующий аккаунт",
        'btn_register_new': "📝 Создать новый аккаунт",

        'login_email_prompt': "📝 <b>Вход в CPM1</b>\n━━━━━━━━━━━━━━━━━━━━━\n📧 Введите email CPM1:",
        'register_email_prompt': "📝 <b>Создание нового аккаунта CPM1</b>\n━━━━━━━━━━━━━━━━━━━━━\n📧 Введите email для нового аккаунта:",
        'enter_pass': "🔐 <b>Введите пароль:</b>",
        'register_pass_prompt': "🔐 <b>Введите пароль для нового аккаунта</b>\n━━━━━━━━━━━━━━━━━━━━━\nПароль (минимум 6 символов):",

        'login_success_cpm1': "✅ <b>Вход в CPM1 выполнен!</b>",
        'login_failed_cpm1': "❌ Ошибка входа в CPM1!\n📧 Email: {email}\n💡 Попробуйте снова:",
        'register_success_cpm1': """✅ <b>Аккаунт успешно создан!</b>
━━━━━━━━━━━━━━━━━━━━━
📧 {email}
━━━━━━━━━━━━━━━━━━━━━
🔐 Пожалуйста, войдите в игру один раз для инициализации аккаунта.""",

        'email_exists': "❌ <b>Email уже существует!</b>\n📧 {email}",
        'weak_password': "❌ <b>Слишком слабый пароль!</b>\nПароль должен быть минимум 6 символов.",
        'invalid_email': "❌ <b>Неверный формат email!</b>",

        # CPM2
        'cpm2_section': """<b>⚡ ЦЕНТР АКТИВАЦИИ CPM2</b>
━━━━━━━━━━━━━━━━━━━━━
🎮 <b>Меню активации</b>""",
        'cpm2_login_prompt': "🔐 Вход в CPM2\n━━━━━━━━━━━━━━━━━━━━━\n📌 Сначала войдите для доступа к активациям.\n━━━━━━━━━━━━━━━━━━━━━\n📧 Введите email CPM2:",
        'login_success_cpm2': "✅ Вход в CPM2 выполнен!\n📧 Email: {email}\n━━━━━━━━━━━━━━━━━━━━━\n📌 Выберите активацию:",
        'login_failed_cpm2': "❌ Ошибка входа в CPM2!\n📧 Email: {email}\n💡 Попробуйте снова:",

        # Меню
        'menu_text': """╔════════════════════════╗
             ⚙️ CPM ИНСТРУМЕНТ ⚙️
╚════════════════════════╝

Привет, <b>{first_name}</b> 👋

Здесь ты найдёшь полезные инструменты
для комфортной игры в CPM.

⚡ Быстрый доступ
🛠️ Удобные инструменты
🎯 Всё в одном месте

━━━━━━━━━━━━━━━━━━━━━
👇 Выберите, что вам нужно""",

        'free_attempt_menu': """🎁 <b>Бесплатная попытка активирована!</b>
Вы можете использовать все функции в этой сессии.
После выхода бесплатная попытка будет использована.

📱 <b>CPM1</b> – Продвинутые активации CPM1
🎮 <b>CPM2</b> – King Rank и генерация аккаунтов

👇 Выберите нужный раздел:""",

        'free_attempt_used': "❌ Вы уже использовали бесплатную попытку!",
        'free_attempt_activated': "🎁 <b>Бесплатная попытка активирована!</b>",

        # Бесплатные функции
        'free_functions_menu': """🎁 <b>Бесплатные функции</b>
━━━━━━━━━━━━━━━━━━━━━
📱 <b>CPM1</b> — Доступ к экономике
🔙 <b>Назад</b> — Вернуться в меню

👇 Выберите раздел:""",

        'free_functions_section': """🎁 <b>Бесплатные функции — CPM1</b>
━━━━━━━━━━━━━━━━━━━━━
📌 Войдите или создайте аккаунт:""",

        'free_attempt_limited': """🎁 <b>Бесплатная попытка активирована!</b>
━━━━━━━━━━━━━━━━━━━━━
📱 <b>CPM1</b> - Базовые функции
🔙 <b>Назад</b> - Вернуться в меню

👇 Выберите раздел:""",

        'free_attempt_section': """🎁 <b>Бесплатный доступ</b>
━━━━━━━━━━━━━━━━━━━━━
Выберите игру:""",

        'btn_cpm1_free': "📱 CPM1 (Бесплатно)",

        # Дашборд CPM1
        'dashboard': """👋 С возвращением!

👤 Ваша информация
━━━━━━━━━━━━━━━━
🆔 Telegram ID: <code>{user_id}</code>
🎖 Роль: {role}

🏎️ CPM ДАШБОРД
━━━━━━━━━━━━━━━━
👤 Имя: <code>{name}</code>
🆔 ID: <code>{local_id}</code>
💵 Деньги: <code>{money}</code>
🪙 Монеты: <code>{coins}</code>
🚗 Машин: <code>{car_count}</code>
📧 <code>{email}</code>
━━━━━━━━━━━━━━━━
👇 Выберите раздел:""",

        # Кнопки дашборда
        'btn_account': "👤 Аккаунт",
        'btn_economy': "💰 Экономика",
        'btn_refresh': "🔄 Обновить",
        'btn_vehicles': "🚗 Транспорт",
        'btn_unlocks': "🔓 Разблокировки",
        'btn_logout': "🚪 Выйти",

        # Секции
        'account_section': "👤 <b>Настройки аккаунта</b>\n━━━━━━━━━━━━━━━━━━━━━\nВыберите опцию:",
        'vehicles_section': "🚗 <b>Транспорт</b>\n━━━━━━━━━━━━━━━━━━━━━\nУправление машинами:",
        'economy_section': "💰 <b>Экономика</b>\n━━━━━━━━━━━━━━━━━━━━━\nУправление финансами:",
        'unlocks_section': "🔓 <b>Разблокировки</b>\n━━━━━━━━━━━━━━━━━━━━━\nРазблокируйте мощные функции:",

        # Кнопки секций
        'btn_change_email': "📝 Сменить Email",
        'btn_change_pass': "🔐 Сменить пароль",
        'btn_change_id': "🆔 Сменить ID",
        'btn_fix_account': "🔧 Исправить аккаунт",
        'btn_clone_account': "📋 Клонировать аккаунт",
        'btn_unlock_all_cars': "🚗 Разблокировать все машины",
        'btn_unlock_car': "🎯 Разблокировать машину",
        'btn_add_money': "💰 Добавить деньги",
        'btn_add_coins': "💎 Добавить монеты",
        'btn_king_rank': "👑 King Rank",
        'btn_w16': "⚡ W16 двигатель",
        'btn_horns': "📯 Клаксоны",
        'btn_smoke': "💨 Дым",
        'btn_animations': "🎭 Разблокировать анимации",
        'btn_wheels': "🛞 Разблокировать колёса",
        'btn_houses': "🏠 Разблокировать дома",
        'btn_complete_levels': "🏆 Завершить уровни",
        'btn_ultimate': "💀 Максимальная разблокировка",

        # Клонирование аккаунта
        'clone_ask_source_email': "📋 <b>Клонирование аккаунта</b>\n━━━━━━━━━━━━━━━━━━━━━\nШаг 1/4: Введите email аккаунта-источника (откуда копируем):",
        'clone_ask_source_pass': "📋 <b>Клонирование аккаунта</b>\n━━━━━━━━━━━━━━━━━━━━━\nШаг 2/4: Введите пароль аккаунта-источника:",
        'clone_ask_target_email': "📋 <b>Клонирование аккаунта</b>\n━━━━━━━━━━━━━━━━━━━━━\nШаг 3/4: Введите email аккаунта-приёмника (куда копируем):",
        'clone_ask_target_pass': "📋 <b>Клонирование аккаунта</b>\n━━━━━━━━━━━━━━━━━━━━━\nШаг 4/4: Введите пароль аккаунта-приёмника:",
        'clone_confirm': """⚠️ <b>Подтверждение клонирования</b>
━━━━━━━━━━━━━━━━━━━━━
📤 Источник: <code>{source}</code>
📥 Приёмник: <code>{target}</code>
━━━━━━━━━━━━━━━━━━━━━
⚠️ <b>ВНИМАНИЕ:</b> ВСЕ данные приёмника (деньги, монеты, машины, уровни, инвентарь) будут ПОЛНОСТЬЮ ПЕРЕЗАПИСАНЫ данными источника!
━━━━━━━━━━━━━━━━━━━━━
Вы уверены?""",
        'clone_in_progress': "⏳ <b>Клонирование аккаунта...</b>\n━━━━━━━━━━━━━━━━━━━━━\nЭто может занять до 1 минуты. Не выходите из бота.",
        'clone_success': "✅ <b>Аккаунт успешно клонирован!</b>\n\n📌 Войдите в аккаунт-приёмник, чтобы проверить данные.",
        'clone_failed': "❌ <b>Не удалось клонировать аккаунт!</b>\n\n{error}",

        # Подтверждения
        'confirm_action': "⚠️ <b>Вы уверены, что хотите выполнить '{feature_name}'?</b>\n\nЭто действие нельзя отменить.",
        'btn_confirm': "✅ Подтвердить",
        'btn_cancel': "❌ Отмена",
        'action_completed': "✅ <b>{feature_name}</b> успешно выполнено!\n{message}",
        'action_failed': "❌ <b>{feature_name}</b> не удалось!\n{message}",

        # Деньги и монеты
        'money_prompt': "💰 <b>Добавить деньги</b>\n━━━━━━━━━━━━━━━━━━━━━\nВыберите сумму:",
        'coins_prompt': "💎 <b>Добавить монеты</b>\n━━━━━━━━━━━━━━━━━━━━━\nВыберите сумму:",
        'btn_50m': "💰 50,000,000",
        'btn_30k': "💎 30,000",
        'btn_500k': "💎 500,000",
        'btn_custom': "✏️ Своя сумма",
        'custom_money_prompt': "✏️ <b>Введите сумму:</b>\n━━━━━━━━━━━━━━━━━━━━━\nОтправьте сумму (макс 50,000,000):",
        'custom_coins_prompt': "✏️ <b>Введите сумму:</b>\n━━━━━━━━━━━━━━━━━━━━━\nОтправьте сумму (макс 500,000):",

        # Смена данных
        'change_email_prompt': "📧 Введите новый email:",
        'change_pass_prompt': "🔑 Введите новый пароль (мин 6 символов):",
        'change_id_prompt': "🆔 <b>Смена ID</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Отправьте новый ID:",

        # Ошибки
        'must_login': "❌ Сначала войдите в систему!",
        'session_expired': "❌ Сессия истекла! Войдите снова.",
        'cannot_load_data': "❌ Не удалось загрузить данные аккаунта",
        'unknown_command': "❌ Неизвестная команда!",
        'invalid_amount': "❌ Введите корректное число!",
        'amount_too_large': "⚠️ Максимум {max_amount:,}",
        'amount_must_be_positive': "❌ Сумма должна быть больше 0!",

        # Разблокировка машин
        'select_car': """🚗 <b>Выберите машину для разблокировки</b>
━━━━━━━━━━━━━━━━━━━━━
Страница {page}/{total_pages} (Показаны {start}-{end} из {total_cars} машин)
━━━━━━━━━━━━━━━━━━━━━
Нажмите на машину для разблокировки.""",

        'unlocking_car': "⏳ Разблокировка машины {car_id}...",
        'car_unlocked': "✅ Машина {car_id} успешно разблокирована!",
        'car_unlock_failed': "❌ Не удалось разблокировать машину {car_id}!\n{error}",

        # Прогресс
        'unlocking_cars_progress': """🚗 <b>Разблокировка машин</b>
━━━━━━━━━━━━━━━━━━━━━
📊 Прогресс: {current}/{total} [{bar}] {percent}%
✅ Успешно: <b>{success}</b>
❌ Ошибок: <b>{fail}</b>
━━━━━━━━━━━━━━━━━━━━━
⏱️ Пожалуйста, подождите...""",

        # Админ
        'admin_stats': "📊 <b>Общая статистика</b>\n━━━━━━━━━━━━━━━━━━━━━\n👥 Пользователей: {users}\n🟢 Сессий: {sessions}\n🔑 Обычных ключей: {normal_keys}\n⏰ Временных ключей: {time_keys}\n🎁 Пробных ключей: {trial_keys}\n🚫 Забанено: {banned}\n💾 Сохранённых аккаунтов: {saved}",

        'btn_admin_stats': "📊 Статистика",
        'btn_broadcast': "📢 Рассылка",
        'btn_manage_keys': "🔑 Управление ключами",
        'btn_time_keys': "⏰ Временные ключи",
        'btn_key_stats': "📊 Статистика ключей",
        'btn_key_users': "👥 Пользователи ключей",
        'btn_refresh_all': "🔄 Обновить всё",
        'btn_ban': "🚫 Бан",
        'btn_unban': "✅ Разбан",
        'btn_logs': "📝 Логи",
        'btn_saved': "💾 Сохранённые",
        'btn_toggle': "⚙️ Переключить",
        'btn_admin': "👑 Админ-панель",

        # Прочее
        'btn_prev': "◀️ Назад",
        'btn_next': "Вперёд ▶️",
        'loading': "⏳ Загрузка...",
        'please_wait': "⏱️ Пожалуйста, подождите...",

                # Обязательная подписка на группу
        'sub_required': """🔒 <b>Требуется подписка</b>
━━━━━━━━━━━━━━━━━━━━━
Чтобы пользоваться ботом, подпишитесь на {chat_name}.

1️⃣ Нажмите «Подписаться на группу»
2️⃣ Вернитесь и нажмите «Проверить подписку»
━━━━━━━━━━━━━━━━━━━━━""",
        'sub_activated': """✅ <b>Подписка подтверждена!</b>
━━━━━━━━━━━━━━━━━━━━━
Доступ к боту открыт.
━━━━━━━━━━━━━━━━━━━━━""",
        'sub_not_yet': "❌ Вы ещё не подписались. Подпишитесь и нажмите «Проверить подписку».",
        'sub_api_error': "⚠️ Не удалось проверить подписку. Telegram временно недоступен. Попробуйте ещё раз.",
        'sub_bot_rights_error': "⚠️ Ошибка конфигурации: бот не может проверить подписку.\nОбратитесь к администратору.",
        'btn_subscribe_group': "📢 Подписаться на группу",
        'btn_check_subscription': "🔄 Проверить подписку",
        'btn_activate_free_trial': "🎁 Активировать бесплатный доступ",
        'free_access_activated': "🎉 <b>Бесплатный доступ активирован!</b>\nВыберите раздел:",

        # Напоминание при потере подписки
        'sub_lost': "🔒 Вы отписались от группы. Доступ закрыт. Подпишитесь снова и нажмите «Проверить подписку».",


        'btn_install_sirens': "🚨 Мигалки на все машины",
        'btn_bulk_clone': "📦 Массовое клонирование",
        'btn_transfer_vinyl': "🎨 Перенос винилов",
        'sirens_in_progress': "⏳ Устанавливаем мигалки на все машины...\n{current}/{total} [{bar}] {percent}%\n✅ Успешно: {success}\n❌ Ошибок: {fail}",
        'sirens_success': "✅ <b>Мигалки установлены!</b>\n\nУспешно: {success}/{total} машин",
        'sirens_failed': "❌ <b>Не удалось установить мигалки!</b>\n\n{error}",
        'bulk_clone_ask_count': "📦 <b>Bulk Clone</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Сколько аккаунтов создать?\n\nВведи число от 1 до 100:",
        'bulk_clone_ask_source_email': "📦 <b>Bulk Clone</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Введи email аккаунта-источника (откуда копируем):",
        'bulk_clone_ask_source_pass': "📦 <b>Bulk Clone</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Введи пароль аккаунта-источника:",
        'bulk_clone_in_progress': "⏳ <b>Bulk Clone запущен</b>\n\nСоздаём {count} аккаунтов и клонируем в них данные...\n⏱️ Это может занять несколько минут.",
        'bulk_clone_success': "✅ <b>Bulk Clone завершён!</b>\n━━━━━━━━━━━━━━━━━━━━━\nУспешно: <b>{success}/{total}</b>\nНеудачно: {fail}",
    
            'btn_clone_credits': "🎟 Кредиты клонирования",
        'profile_credits_inf': "🎟 Кредиты клонирования: <code>∞</code>",
        'profile_credits_total': "🎟 Кредиты клонирования: <code>{total}</code>",
        'profile_credits_breakdown_free': "🆓 Бесплатные попытки: <code>{free}/2</code>",
        'profile_credits_breakdown_paid': "💳 Платные попытки: <code>{paid}</code>",
        'profile_credits_breakdown_monthly': "📅 Подписка: <code>{monthly}</code> (до {expires})",
        'profile_credits_next_free': "⏳ Следующая бесплатная через: <code>{time}</code>",
        'insufficient_credits': "❌ Недостаточно кредитов клонирования! У вас доступно: {available}.",
        'clone_limit_unlimited': "⚠️ Для безлимитного тарифа максимум <b>100 аккаунтов</b> за одну операцию.",
        'clone_ask_count': "📦 <b>Сколько аккаунтов клонировать?</b>\n━━━━━━━━━━━━━━━━━━━━━\nДоступно кредитов: <b>{available}</b>\n\nВведите число от 1 до {max_limit}:",
        'clone_success_report': "✅ <b>Клонирование завершено!</b>\n\nУспешно: <b>{success}</b>\nОшибок: <b>{fail}</b>\n\n💰 Списано кредитов: <b>{charged}</b>\n💳 Остаток: <b>{remaining}</b>",
        
        # Пакеты
        'btn_buy_5_attempts': "⭐ 5 попыток — 15 Stars",
        'btn_buy_10_attempts': "⭐ 10 попыток — 25 Stars",
        'btn_buy_40_attempts': "⭐ 40 попыток — 50 Stars",
        'btn_buy_100_attempts': "⭐ 100 попыток — 100 Stars",
        'btn_monthly_plans': "📅 Месячные тарифы",
        'btn_buy_monthly_100': "📅 Подписка (100/мес) — 150 Stars",
        'btn_buy_monthly_200': "📅 Подписка (200/мес) — 200 Stars",
        'btn_buy_monthly_inf': "♾ Месячный безлимит — 500 Stars",
        'monthly_plans_menu': "📅 <b>Выберите месячный тариф</b>\n━━━━━━━━━━━━━━━━━━━━━\nВыберите подходящий лимит клонирований на месяц:",
        'btn_buy_lifetime_inf': "👑 Вечный безлимит — 1000 Stars",

        'btn_normal_key_main': "🔑 Активировать ключ",
        'confirm_mass_clone_msg': "⚠️ <b>Вы уверены, что хотите воспользоваться функцией 'Массовое клонирование'?</b>",
        'btn_yes': "✅ Да, продолжить",
        'btn_no': "❌ Нет, отмена",
        'btn_cancel_action': "❌ Отмена",
        'mass_clone_confirm_data': "📋 <b>Проверьте данные для клонирования:</b>\n\n📧 Email источника: <code>{email}</code>\n🔑 Пароль: <code>{password}</code>\n🔢 Количество: <b>{count}</b>\n\nВсе верно?",
        'btn_confirm_start': "✅ Подтвердить и начать",
        'btn_change_data': "✏️ Изменить данные",
        'normal_key_success': "✅ Normal Key активирован!\nТеперь у вас безлимитные клонирования (до 100 за раз).",

        'vinyl_success': "✅ Винилы успешно перенесены!\nС машины: {source_name}\nНа машину: {target_name}",
        'vinyl_failed': "❌ Не удалось перенести винилы!\n{error}",
        'vinyl_no_cars': "❌ У вас нет машин для переноса винилов.",
        'vinyl_same_car': "❌ Нельзя перенести винилы на ту же самую машину!",
        'vinyl_select_source': "🎨 <b>Выберите машину-донора (откуда берем винилы)</b>",
        'vinyl_select_target': "🎨 <b>Выберите машину-цель (куда наносим винилы)</b>\nДонор: {source_name}",


                # --- Vinyl Preview & Confirm ---
        'vinyl_preview_source': "📸 <b>Выбор автомобиля</b>\n\n🚗 Автомобиль: {car_name}\n🆔 ID: {car_id}\n\n⚠️ Вы уверены, что хотите выбрать этот автомобиль в качестве <b>ИСТОЧНИКА</b> винила?",
        'vinyl_preview_target': "📸 <b>Выбор автомобиля</b>\n\n🚗 Автомобиль: {car_name}\n🆔 ID: {car_id}\n\n⚠️ Вы уверены, что хотите перенести винил <b>НА ЭТОТ</b> автомобиль?",
        'vinyl_summary': "🚗 <b>Перенос винила</b>\n━━━━━━━━━━━━━━━━\n📤 Откуда: {src_name}\n📥 Куда: {tgt_name}\n\n⚠️ Проверьте выбранные автомобили перед продолжением.",
        'btn_yes_select': "✅ Да, выбрать",
        'btn_back_list': "🔙 Назад",
        
        # --- Unlock Preview & Confirm ---
        'unlock_preview': "🔓 <b>Разблокировка автомобиля</b>\n\n🚗 Автомобиль: {car_name}\n🆔 ID: {car_id}\n\n⚠️ Вы уверены, что хотите разблокировать этот автомобиль?",
        'btn_yes_unlock': "✅ Да, разблокировать",
        
        # --- Mass Cloning ---
        'session_expired_clone': "❌ <b>Сессия аккаунта недействительна</b>\n\nПожалуйста, войдите в аккаунт заново, чтобы продолжить массовое клонирование.",
        'btn_login_again': "🔐 Войти в аккаунт",
        'no_photo': "📸 <i>(Фото отсутствует)</i>",
    
    },

    'en': {
        # Start menu
        'welcome': """╔════════════════════════╗
                     ⚙️ CPM TOOL ⚙️
╚════════════════════════╝

Hey, <b>{first_name}</b> 👋

Here you'll find useful tools
for a smooth CPM experience.

⚡ Quick access
🛠️ Handy tools
🎯 Everything in one place

━━━━━━━━━━━━━━━━━━━━━
👇 Choose what you need""",

        'choose_language': "🌍 <b>Выберите язык / Choose language:</b>",
        'language_changed': "✅ Language changed to English!",

        # Buttons
        'btn_keys': "🔑 Keys",
        'btn_buy_plan': "🛒 Buy Plan",
        'btn_free_attempt': "🎁 Free Attempt (1x)",
        'btn_free_functions': "🎁 Free Functions",
        'btn_back': "🔙 Back",
        'btn_back_to_menu': "🔙 Back to Menu",
        'btn_contact_owner': "📞 Contact Owner",
        'btn_normal_key': "🔑 Normal Key",
        'btn_time_key': "⏰ Time Key",
        'btn_buy_1d': "⭐️ 1 day — 50 Stars",
        'btn_buy_1m': "⭐️ 1 month — 500 Stars",
        'btn_change_language': "Change Language",

        # Messages
        'no_access': "❌ No valid key or premium access! Please buy a plan in /start.",
        'banned': "🚫 You are banned!",
        'not_admin': "❌ <b>Admins only!</b>",
        'admin_panel': "👑 <b>Admin Panel</b>",
        'logout': "🚪 <b>Logged out</b>",
        'logged_out_cpm1': "🚪 Logged out from CPM1",

        # Keys
        'key_title': "🔑 <b>Enter activation key:</b>",
        'key_success': "✅ <b>Activated!</b>",
        'wrong_key': "❌ Invalid key!",
        'key_expired': "❌ Key expired!",
        'key_used': "❌ Key already used!",
        'time_key_title': "⏰ <b>Enter Time Key:</b>",
        'time_key_activated': "✅ Key activated successfully!\n⏱️ Valid for {hours} hours\n📅 Expires: {expires}",

        # Buy plan
        'buy_plan_text': """🛠️ CPM TOOL BOT

You need unlimited access or Cash balance to use the bot services.

<b>Contact Owner</b>""",

        'contact_owner_text': """📞 <b>Contact Owner</b>
━━━━━━━━━━━━━━━━━━━━━
👤 Owner: @shamsiddin_m1
📢 Channel: @epstain_cars
━━━━━━━━━━━━━━━━━━━━━
For support, issues, or custom plans.""",

        'payment_success': """✅ **Payment successful!**
━━━━━━━━━━━━━━━━━━━━━
🎉 You now have full access until:
<code>{expires}</code>
━━━━━━━━━━━━━━━━━━━━━
Use /menu to get started.""",

        # CPM1 sections
        'cpm1_access': "🔐 <b>CPM1 Access</b>\n━━━━━━━━━━━━━━━━━━━━━\nChoose an option below:",
        'btn_login_existing': "🔑 Login to Existing Account",
        'btn_register_new': "📝 Create New Account",

        'login_email_prompt': "📝 <b>Login to CPM1</b>\n━━━━━━━━━━━━━━━━━━━━━\n📧 Enter CPM1 email:",
        'register_email_prompt': "📝 <b>Create New CPM1 Account</b>\n━━━━━━━━━━━━━━━━━━━━━\n📧 Enter email for new account:",
        'enter_pass': "🔐 <b>Enter password:</b>",
        'register_pass_prompt': "🔐 <b>Enter password for new account</b>\n━━━━━━━━━━━━━━━━━━━━━\nPassword (min 6 characters):",

        'login_success_cpm1': "✅ <b>Logged in to CPM1!</b>",
        'login_failed_cpm1': "❌ CPM1 Login failed!\n📧 Email: {email}\n💡 Try again:",
        'register_success_cpm1': """✅ <b>Account created successfully!</b>
━━━━━━━━━━━━━━━━━━━━━
📧 {email}
━━━━━━━━━━━━━━━━━━━━━
🔐 Please login to the game once to initialize your account.""",

        'email_exists': "❌ <b>Email already exists!</b>\n📧 {email}",
        'weak_password': "❌ <b>Password too weak!</b>\nPassword must be at least 6 characters.",
        'invalid_email': "❌ <b>Invalid email format!</b>",

        # CPM2
        'cpm2_section': """<b>⚡ CPM2 ACTIVATION CENTER</b>
━━━━━━━━━━━━━━━━━━━━━
🎮 <b>Activation Menu</b>""",
        'cpm2_login_prompt': "🔐 Login to CPM2\n━━━━━━━━━━━━━━━━━━━━━\n📌 Login first to access activations.\n━━━━━━━━━━━━━━━━━━━━━\n📧 Enter CPM2 email:",
        'login_success_cpm2': "✅ Logged in to CPM2!\n📧 Email: {email}\n━━━━━━━━━━━━━━━━━━━━━\n📌 Choose activation:",
        'login_failed_cpm2': "❌ CPM2 Login failed!\n📧 Email: {email}\n💡 Try again:",

        # Menu
        'menu_text': """╔════════════════════════╗
                     ⚙️ CPM TOOL ⚙️
╚════════════════════════╝

Hey, <b>{first_name}</b> 👋

Here you'll find useful tools
for a smooth CPM experience.

⚡ Quick access
🛠️ Handy tools
🎯 Everything in one place

━━━━━━━━━━━━━━━━━━━━━
👇 Choose what you need""",

        'free_attempt_menu': """🎁 <b>Free attempt activated!</b>
You can use all features for this session.
Once you logout, the free attempt will be consumed.

📱 <b>CPM1</b> – Advanced CPM1 activations
🎮 <b>CPM2</b> – King Rank & Account Generation

👇 Choose the appropriate section below:""",

        'free_attempt_used': "❌ You have already used your free attempt!",
        'free_attempt_activated': "🎁 <b>Free attempt activated!</b>",

        # Free functions
        'free_functions_menu': """🎁 <b>Free Functions</b>
━━━━━━━━━━━━━━━━━━━━━
📱 <b>CPM1</b> — Access to Economy
🔙 <b>Back</b> — Return to menu

👇 Choose a section:""",

        'free_functions_section': """🎁 <b>Free Functions — CPM1</b>
━━━━━━━━━━━━━━━━━━━━━
📌 Login or create account:""",

        'free_attempt_limited': """🎁 <b>Free attempt activated!</b>
━━━━━━━━━━━━━━━━━━━━━
📱 <b>CPM1</b> - Basic features
🔙 <b>Back</b> - Return to menu

👇 Choose a section:""",

        'free_attempt_section': """🎁 <b>Free Access</b>
━━━━━━━━━━━━━━━━━━━━━
Choose a game:""",

        'btn_cpm1_free': "📱 CPM1 (Free)",

        # CPM1 Dashboard
        'dashboard': """👋 Welcome back!

👤 Your Information
━━━━━━━━━━━━━━━━
🆔 Telegram ID: <code>{user_id}</code>
🎖 Role: {role}

🏎️ CPM DASHBOARD
━━━━━━━━━━━━━━━━
👤 Name: <code>{name}</code>
🆔 ID: <code>{local_id}</code>
💵 Money: <code>{money}</code>
🪙 Coins: <code>{coins}</code>
🚗 Cars owned: <code>{car_count}</code>
📧 <code>{email}</code>
━━━━━━━━━━━━━━━━
👇 Choose a section:""",

        # Dashboard buttons
        'btn_account': "👤 Account",
        'btn_economy': "💰 Economy",
        'btn_refresh': "🔄 Refresh Info",
        'btn_vehicles': "🚗 Vehicles",
        'btn_unlocks': "🔓 Unlocks",
        'btn_logout': "🚪 Logout",

        # Sections
        'account_section': "👤 <b>Account Settings</b>\n━━━━━━━━━━━━━━━━━━━━━\nChoose an option:",
        'vehicles_section': "🚗 <b>Vehicles</b>\n━━━━━━━━━━━━━━━━━━━━━\nManage your cars:",
        'economy_section': "💰 <b>Economy</b>\n━━━━━━━━━━━━━━━━━━━━━\nManage your finances:",
        'unlocks_section': "🔓 <b>Unlocks</b>\n━━━━━━━━━━━━━━━━━━━━━\nUnlock powerful features:",

        # Section buttons
        'btn_change_email': "📝 Change Email",
        'btn_change_pass': "🔐 Change Password",
        'btn_change_id': "🆔 Change ID",
        'btn_fix_account': "🔧 Fix Account",
        'btn_clone_account': "📋 Clone Account",
        'btn_unlock_all_cars': "🚗 Unlock All Cars",
        'btn_unlock_car': "🎯 Unlock Car",
        'btn_add_money': "💰 Add Money",
        'btn_add_coins': "💎 Add Coins",
        'btn_king_rank': "👑 King Rank",
        'btn_w16': "⚡ W16 Engine",
        'btn_horns': "📯 Horns",
        'btn_smoke': "💨 Smoke",
        'btn_animations': "🎭 Unlock Animations",
        'btn_wheels': "🛞 Unlock Wheels",
        'btn_houses': "🏠 Unlock Houses",
        'btn_complete_levels': "🏆 Complete Levels",
        'btn_ultimate': "💀 Ultimate Unlock",

        # Account cloning
        'clone_ask_source_email': "📋 <b>Account Cloning</b>\n━━━━━━━━━━━━━━━━━━━━━\nStep 1/4: Enter source account email (copy FROM):",
        'clone_ask_source_pass': "📋 <b>Account Cloning</b>\n━━━━━━━━━━━━━━━━━━━━━\nStep 2/4: Enter source account password:",
        'clone_ask_target_email': "📋 <b>Account Cloning</b>\n━━━━━━━━━━━━━━━━━━━━━\nStep 3/4: Enter target account email (copy TO):",
        'clone_ask_target_pass': "📋 <b>Account Cloning</b>\n━━━━━━━━━━━━━━━━━━━━━\nStep 4/4: Enter target account password:",
        'clone_confirm': """⚠️ <b>Clone Confirmation</b>
━━━━━━━━━━━━━━━━━━━━━
📤 Source: <code>{source}</code>
📥 Target: <code>{target}</code>
━━━━━━━━━━━━━━━━━━━━━
⚠️ <b>WARNING:</b> ALL target data (money, coins, cars, levels, inventory) will be FULLY OVERWRITTEN with source data!
━━━━━━━━━━━━━━━━━━━━━
Are you sure?""",
        'clone_in_progress': "⏳ <b>Cloning account...</b>\n━━━━━━━━━━━━━━━━━━━━━\nThis may take up to 1 minute. Don't close the bot.",
        'clone_success': "✅ <b>Account cloned successfully!</b>\n\n📌 Login to the target account to verify.",
        'clone_failed': "❌ <b>Failed to clone account!</b>\n\n{error}",

        # Confirmations
        'confirm_action': "⚠️ <b>Are you sure you want to execute '{feature_name}'?</b>\n\nThis action cannot be undone.",
        'btn_confirm': "✅ Confirm",
        'btn_cancel': "❌ Cancel",
        'action_completed': "✅ <b>{feature_name}</b> completed successfully!\n{message}",
        'action_failed': "❌ <b>{feature_name}</b> failed!\n{message}",

        # Money and coins
        'money_prompt': "💰 <b>Add Money</b>\n━━━━━━━━━━━━━━━━━━━━━\nChoose an amount to add:",
        'coins_prompt': "💎 <b>Add Coins</b>\n━━━━━━━━━━━━━━━━━━━━━\nChoose an amount to add:",
        'btn_50m': "💰 50,000,000",
        'btn_30k': "💎 30,000",
        'btn_500k': "💎 500,000",
        'btn_custom': "✏️ Custom Amount",
        'custom_money_prompt': "✏️ <b>Enter custom amount:</b>\n━━━━━━━━━━━━━━━━━━━━━\nSend the amount (max 50,000,000):",
        'custom_coins_prompt': "✏️ <b>Enter custom amount:</b>\n━━━━━━━━━━━━━━━━━━━━━\nSend the amount (max 500,000):",

        # Change data
        'change_email_prompt': "📧 Enter new email:",
        'change_pass_prompt': "🔑 Enter new password (min 6 characters):",
        'change_id_prompt': "🆔 <b>Change ID</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Send the new ID:",

        # Errors
        'must_login': "❌ You must login first!",
        'session_expired': "❌ Session expired! Login again.",
        'cannot_load_data': "❌ Cannot load account data",
        'unknown_command': "❌ Unknown command!",
        'invalid_amount': "❌ Enter a valid number!",
        'amount_too_large': "⚠️ Maximum is {max_amount:,}",
        'amount_must_be_positive': "❌ Amount must be greater than 0!",

        # Car unlock
        'select_car': """🚗 <b>Select a car to unlock</b>
━━━━━━━━━━━━━━━━━━━━━
Page {page}/{total_pages} (Showing {start}-{end} of {total_cars} cars)
━━━━━━━━━━━━━━━━━━━━━
Click on a car to unlock it.""",

        'unlocking_car': "⏳ Unlocking car {car_id}...",
        'car_unlocked': "✅ Car {car_id} unlocked successfully!",
        'car_unlock_failed': "❌ Failed to unlock car {car_id}!\n{error}",

        # Progress
        'unlocking_cars_progress': """🚗 <b>Unlocking Cars</b>
━━━━━━━━━━━━━━━━━━━━━
📊 Progress: {current}/{total} [{bar}] {percent}%
✅ Success: <b>{success}</b>
❌ Failed: <b>{fail}</b>
━━━━━━━━━━━━━━━━━━━━━
⏱️ Please wait...""",

        # Admin
        'admin_stats': "📊 <b>General Statistics</b>\n━━━━━━━━━━━━━━━━━━━━━\n👥 Users: {users}\n🟢 Sessions: {sessions}\n🔑 Normal Keys: {normal_keys}\n⏰ Time Keys: {time_keys}\n🎁 Trial Keys: {trial_keys}\n🚫 Banned: {banned}\n💾 Saved Accounts: {saved}",

        'btn_admin_stats': "📊 Stats",
        'btn_broadcast': "📢 Broadcast",
        'btn_manage_keys': "🔑 Manage Keys",
        'btn_time_keys': "⏰ Time Keys",
        'btn_key_stats': "📊 Key Stats",
        'btn_key_users': "👥 Key Users",
        'btn_refresh_all': "🔄 Refresh All",
        'btn_ban': "🚫 Ban",
        'btn_unban': "✅ Unban",
        'btn_logs': "📝 Logs",
        'btn_saved': "💾 Saved Accounts",
        'btn_toggle': "⚙️ Toggle Status",
        'btn_admin': "👑 Admin Panel",

        # Misc
        'btn_prev': "◀️ Prev",
        'btn_next': "Next ▶️",
        'loading': "⏳ Loading...",
        'please_wait': "⏱️ Please wait...",

                # Required subscription
        'sub_required': """🔒 <b>Subscription required</b>
━━━━━━━━━━━━━━━━━━━━━
To use the bot, subscribe to {chat_name}.

1️⃣ Tap "Subscribe to group"
2️⃣ Come back and tap "Check subscription"
━━━━━━━━━━━━━━━━━━━━━""",
        'sub_activated': """✅ <b>Subscription confirmed!</b>
━━━━━━━━━━━━━━━━━━━━━
Bot access is now open.
━━━━━━━━━━━━━━━━━━━━━""",
        'sub_not_yet': "❌ You are not subscribed yet. Subscribe and tap 'Check subscription'.",
        'sub_api_error': "⚠️ Couldn't verify subscription. Telegram is temporarily unavailable. Try again.",
        'sub_bot_rights_error': "⚠️ Configuration error: bot can't verify subscription.\nContact the administrator.",
        'btn_subscribe_group': "📢 Subscribe to group",
        'btn_check_subscription': "🔄 Check subscription",
        'btn_activate_free_trial': "🎁 Activate free access",
        'free_access_activated': "🎉 <b>Free access activated!</b>\nChoose a section:",

        # Subscription lost reminder
        'sub_lost': "🔒 You unsubscribed from the group. Access closed. Subscribe again and tap 'Check subscription'.",


        'btn_install_sirens': "🚨 Sirens to all cars",
        'btn_transfer_vinyl': "🎨 Transfer Designs",
        'btn_bulk_clone': "📦 Bulk Clone Accounts",
        'sirens_in_progress': "⏳ Installing sirens on all cars...\n{current}/{total} [{bar}] {percent}%\n✅ Success: {success}\n❌ Failed: {fail}",
        'sirens_success': "✅ <b>Sirens installed!</b>\n\nSuccess: {success}/{total} cars",
        'sirens_failed': "❌ <b>Failed to install sirens!</b>\n\n{error}",
        'bulk_clone_ask_count': "📦 <b>Bulk Clone</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 How many accounts to create?\n\nEnter a number from 1 to 100:",
        'bulk_clone_ask_source_email': "📦 <b>Bulk Clone</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Enter source account email (copy FROM):",
        'bulk_clone_ask_source_pass': "📦 <b>Bulk Clone</b>\n━━━━━━━━━━━━━━━━━━━━━\n📌 Enter source account password:",
        'bulk_clone_in_progress': "⏳ <b>Bulk Clone started</b>\n\nCreating {count} accounts and cloning data...\n⏱️ This may take several minutes.",
        'bulk_clone_success': "✅ <b>Bulk Clone complete!</b>\n━━━━━━━━━━━━━━━━━━━━━\nSuccess: <b>{success}/{total}</b>\nFailed: {fail}",




                'btn_clone_credits': "🎟 Clone Credits",
        'profile_credits_inf': "🎟 Clone Credits: <code>∞</code>",
        'profile_credits_total': "🎟 Clone Credits: <code>{total}</code>",
        'profile_credits_breakdown_free': "🆓 Free attempts: <code>{free}/2</code>",
        'profile_credits_breakdown_paid': "💳 Paid attempts: <code>{paid}</code>",
        'profile_credits_breakdown_monthly': "📅 Subscription: <code>{monthly}</code> (until {expires})",
        'profile_credits_next_free': "⏳ Next free attempt in: <code>{time}</code>",
        'insufficient_credits': "❌ Insufficient clone credits! Available: {available}.",
        'clone_limit_unlimited': "⚠️ For unlimited plans, maximum <b>100 accounts</b> per operation.",
        'clone_ask_count': "📦 <b>How many accounts to clone?</b>\n━━━━━━━━━━━━━━━━━━━━━\nAvailable credits: <b>{available}</b>\n\nEnter a number from 1 to {max_limit}:",
        'clone_success_report': "✅ <b>Cloning complete!</b>\n\nSuccess: <b>{success}</b>\nFailed: <b>{fail}</b>\n\n💰 Credits charged: <b>{charged}</b>\n💳 Remaining: <b>{remaining}</b>",
        
        # Пакеты
        'btn_buy_5_attempts': "⭐ 5 attempts — 15 Stars",
        'btn_buy_10_attempts': "⭐ 10 attempts — 25 Stars",
        'btn_buy_40_attempts': "⭐ 40 attempts — 50 Stars",
        'btn_buy_100_attempts': "⭐ 100 attempts — 100 Stars",
        'btn_monthly_plans': "📅 Monthly Plans",
        'btn_buy_monthly_100': "📅 Subscription (100/mo) — 150 Stars",
        'btn_buy_monthly_200': "📅 Subscription (200/mo) — 200 Stars",
        'btn_buy_monthly_inf': "♾ Monthly Unlimited — 500 Stars",
        'monthly_plans_menu': "📅 <b>Choose a Monthly Plan</b>\n━━━━━━━━━━━━━━━━━━━━━\nSelect your preferred monthly clone limit:",
        'btn_buy_lifetime_inf': "👑 Lifetime Unlimited — 1000 Stars",
   
        'btn_normal_key_main': "🔑 Activate Normal Key",
        'confirm_mass_clone_msg': "⚠️ <b>Are you sure you want to use 'Mass Cloning'?</b>",
        'btn_yes': "✅ Yes, continue",
        'btn_no': "❌ No, cancel",
        'btn_cancel_action': "❌ Cancel",
        'mass_clone_confirm_data': "📋 <b>Check cloning data:</b>\n\n📧 Source Email: <code>{email}</code>\n🔑 Password: <code>{password}</code>\n🔢 Count: <b>{count}</b>\n\nIs everything correct?",
        'btn_confirm_start': "✅ Confirm and Start",
        'btn_change_data': "✏️ Change data",
        'normal_key_success': "✅ Normal Key activated!\nYou now have unlimited cloning (up to 100 at a time).",

        'vinyl_success': "✅ Designs successfully transferred!\nFrom: {source_name}\nTo: {target_name}",
        'vinyl_failed': "❌ Failed to transfer designs!\n{error}",
        'vinyl_no_cars': "❌ You have no cars to transfer designs.",
        'vinyl_same_car': "❌ Cannot transfer designs to the same car!",
        'vinyl_select_source': "🎨 <b>Select source car (copy FROM)</b>",
        'vinyl_select_target': "🎨 <b>Select target car (paste TO)</b>\nSource: {source_name}",


                # --- Vinyl Preview & Confirm ---
        'vinyl_preview_source': "📸 <b>Car Selection</b>\n\n🚗 Vehicle: {car_name}\n🆔 ID: {car_id}\n\n⚠️ Are you sure you want to select this vehicle as the <b>SOURCE</b> car for vinyl transfer?",
        'vinyl_preview_target': "📸 <b>Car Selection</b>\n\n🚗 Vehicle: {car_name}\n🆔 ID: {car_id}\n\n⚠️ Are you sure you want to transfer the design <b>TO THIS</b> vehicle?",
        'vinyl_summary': "🚗 <b>Vinyl Transfer</b>\n━━━━━━━━━━━━━━━━\n📤 From: {src_name}\n📥 To: {tgt_name}\n\n⚠️ Please verify the selected vehicles before continuing.",
        'btn_yes_select': "✅ Yes, select",
        'btn_back_list': "🔙 Back",
        
        # --- Unlock Preview & Confirm ---
        'unlock_preview': "🔓 <b>Car Unlocking</b>\n\n🚗 Vehicle: {car_name}\n🆔 ID: {car_id}\n\n⚠️ Are you sure you want to unlock this vehicle?",
        'btn_yes_unlock': "✅ Yes, unlock",
        
        # --- Mass Cloning ---
        'session_expired_clone': "❌ <b>Account Session Expired</b>\n\nPlease log in again to continue mass cloning.",
        'btn_login_again': "🔐 Log In",
        'no_photo': "📸 <i>(Photo not available)</i>",
    }
}


def get_text(lang: str, key: str, **kwargs) -> str:
    """Get text in specified language"""
    if lang not in TEXTS:
        lang = 'en'
    
    text = TEXTS[lang].get(key, TEXTS['en'].get(key, f"Missing text: {key}"))
    
    if kwargs:
        try:
            text = text.format(**kwargs)
        except KeyError as e:
            print(f"Missing key in format: {e}")
        except Exception as e:
            print(f"Format error: {e}")
    
    return text