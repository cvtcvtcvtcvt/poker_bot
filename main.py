"""
ГЛАВНЫЙ ФАЙЛ TELEGRAM БОТА ДЛЯ ПОКЕРНОГО КЛУБА
Полная версия с управлением админами и редактированием информации
"""

# ============ ИМПОРТЫ ============
import asyncio
import logging
from datetime import datetime

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

# Импорты из наших файлов
from config import (
    BOT_TOKEN, CLUB_NAME, RULES_URL, ADMIN_IDS,
    TOURNAMENT_DATE, TOURNAMENT_TIME, TOURNAMENT_BUYIN,
    TOURNAMENT_LOCATION, CLUB_DESCRIPTION, CONTACT_INFO,
    update_club_info, is_admin, is_super_admin,
    add_admin, remove_admin, load_admins, refresh_admins,
    SUPER_ADMIN_ID
)
from database import db
from keyboards import *
from states import Registration, AdminEdit, AdminManagement

# ============ НАСТРОЙКА ЛОГИРОВАНИЯ ============
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============ ИНИЦИАЛИЗАЦИЯ БОТА ============
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)


# ============ КОМАНДА /start ============
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    """Приветствие и главное меню"""
    user_name = message.from_user.first_name

    welcome_text = f"""
🎰 <b>ДОБРО ПОЖАЛОВАТЬ В {CLUB_NAME}!</b> 🎰

Привет, {user_name}! 👋

<b>С помощью этого бота ты можешь:</b>
✅ Зарегистрироваться на покерный турнир
✅ Ознакомиться с регламентом клуба
✅ Посмотреть свои регистрационные данные
✅ Получить информацию о ближайших турнирах

<b>Выбери действие в меню ниже:</b>
👇👇👇
    """

    await message.answer(
        welcome_text,
        reply_markup=get_start_keyboard(),
        parse_mode="HTML"
    )

    logger.info(f"User @{message.from_user.username} ({message.from_user.id}) started bot")


# ============ ИНФОРМАЦИЯ О КЛУБЕ ============
@dp.callback_query(F.data == "about")
async def about_club(callback: types.CallbackQuery):
    """Информация о клубе и ближайшем турнире"""
    text = f"""
🏆 <b>{CLUB_NAME}</b> 🏆

━━━━━━━━━━━━━━━━━━━━━
<b>🎯 БЛИЖАЙШИЙ ТУРНИР</b>
━━━━━━━━━━━━━━━━━━━━━

📅 <b>Дата:</b> {TOURNAMENT_DATE}
⏰ <b>Время:</b> {TOURNAMENT_TIME}
💰 <b>Бай-ин:</b> {TOURNAMENT_BUYIN}
📍 <b>Адрес:</b> {TOURNAMENT_LOCATION}
📝 <b>Регистрация:</b> до 23:59 дня турнира

━━━━━━━━━━━━━━━━━━━━━
<b>📋 ФОРМАТ ТУРНИРА</b>
━━━━━━━━━━━━━━━━━━━━━

• Техасский Холдем (No Limit)
• Блайнды: 20 минут
• Стартовый стек: 5000 фишек
• Реэнтри: до 5 уровня
• Призовой фонд: 70% от бай-инов

━━━━━━━━━━━━━━━━━━━━━
<b>⚖️ ПРАВИЛА КЛУБА</b>
━━━━━━━━━━━━━━━━━━━━━

🔹 Игроки должны быть старше 18 лет
🔹 Запрещены оскорбления и неспортивное поведение
🔹 Решение дилера является окончательным
🔹 {CLUB_DESCRIPTION}

━━━━━━━━━━━━━━━━━━━━━
📜 <a href="{RULES_URL}">ПОЛНЫЙ ТЕКСТ РЕГЛАМЕНТА</a>
━━━━━━━━━━━━━━━━━━━━━

📞 <b>Контакты:</b> {CONTACT_INFO}
    """

    await callback.message.answer(
        text,
        reply_markup=get_start_keyboard(),
        parse_mode="HTML",
        disable_web_page_preview=True
    )
    await callback.answer()


# ============ НАЧАЛО РЕГИСТРАЦИИ ============
@dp.callback_query(F.data == "register")
async def start_registration(callback: types.CallbackQuery, state: FSMContext):
    """Запуск процесса регистрации"""

    # Проверка на повторную регистрацию
    if db.check_registered(callback.from_user.id):
        await callback.message.answer(
            "⚠️ <b>Вы уже зарегистрированы на турнир!</b>\n\n"
            "Ваши данные сохранены в системе.\n"
            "Если нужно изменить информацию - обратитесь к администратору.\n\n"
            "📋 Посмотреть свои данные: «МОИ ДАННЫЕ» в главном меню",
            reply_markup=get_start_keyboard(),
            parse_mode="HTML"
        )
        await callback.answer()
        return

    await callback.message.answer(
        "📝 <b>РЕГИСТРАЦИЯ НА ТУРНИР</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "<b>Шаг 1 из 4</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "✏️ <b>Введите ваше ФИО полностью:</b>\n"
        "└ <i>Пример: Иванов Иван Иванович</i>\n\n"
        "❗️ Минимум: Имя и Фамилия",
        parse_mode="HTML"
    )

    await state.set_state(Registration.full_name)
    await callback.answer()


# ============ ОБРАБОТКА ФИО ============
@dp.message(Registration.full_name)
async def process_full_name(message: types.Message, state: FSMContext):
    """Принимает и валидирует ФИО"""

    full_name = message.text.strip()
    words = full_name.split()

    if len(words) < 2:
        await message.answer(
            "❌ <b>Ошибка ввода</b>\n\n"
            "Пожалуйста, введите Имя и Фамилию.\n"
            "Пример: <i>Иванов Иван</i>\n\n"
            "Попробуйте снова:",
            parse_mode="HTML"
        )
        return

    await state.update_data(full_name=full_name)

    await message.answer(
        "📅 <b>Шаг 2 из 4</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🗓 <b>Введите дату рождения:</b>\n"
        "└ <i>Формат: ДД.ММ.ГГГГ</i>\n"
        "└ <i>Пример: 15.05.1990</i>\n\n"
        "⚠️ <b>Важно:</b> Регистрация доступна только с 18 лет",
        parse_mode="HTML"
    )

    await state.set_state(Registration.birth_date)


# ============ ОБРАБОТКА ДАТЫ РОЖДЕНИЯ ============
@dp.message(Registration.birth_date)
async def process_birth_date(message: types.Message, state: FSMContext):
    """Принимает и валидирует дату рождения, проверяет возраст"""

    date_text = message.text.strip()

    try:
        day, month, year = map(int, date_text.split('.'))
        birth_date = datetime(year, month, day)

        # Расчет возраста
        today = datetime.now()
        age = today.year - birth_date.year
        if (today.month, today.day) < (birth_date.month, birth_date.day):
            age -= 1

        if age < 18:
            await message.answer(
                "❌ <b>Регистрация недоступна</b>\n\n"
                "К сожалению, вам меньше 18 лет.\n"
                "Участие в турнирах клуба разрешено только совершеннолетним.\n\n"
                "Повторите ввод даты рождения:",
                parse_mode="HTML"
            )
            return

    except (ValueError, IndexError):
        await message.answer(
            "❌ <b>Неверный формат даты</b>\n\n"
            "Используйте формат: <i>ДД.ММ.ГГГГ</i>\n"
            "Пример: <i>15.05.1990</i>\n\n"
            "Попробуйте снова:",
            parse_mode="HTML"
        )
        return

    await state.update_data(birth_date=date_text)

    await message.answer(
        "🎭 <b>Шаг 3 из 4</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "✏️ <b>Введите ваш покерный псевдоним (ник):</b>\n"
        "└ <i>Как вас будут называть за столом</i>\n"
        "└ <i>Пример: SnapDonkPro, PokerKing, LuckyFish</i>\n\n"
        "❗️ Минимум 2 символа",
        parse_mode="HTML"
    )

    await state.set_state(Registration.nickname)


# ============ ОБРАБОТКА ПОКЕРНОГО НИКА ============
@dp.message(Registration.nickname)
async def process_nickname(message: types.Message, state: FSMContext):
    """Принимает и валидирует покерный псевдоним"""

    nickname = message.text.strip()

    if len(nickname) < 2:
        await message.answer(
            "❌ <b>Слишком короткий ник</b>\n\n"
            "Минимальная длина: 2 символа\n"
            "Примеры: <i>AA, Fish, Pro</i>\n\n"
            "Попробуйте снова:",
            parse_mode="HTML"
        )
        return

    # Проверка на запрещенные символы
    forbidden_chars = '@#$%^&*()+='
    if any(char in nickname for char in forbidden_chars):
        await message.answer(
            "❌ <b>Недопустимые символы</b>\n\n"
            "Ник может содержать буквы, цифры и символы: _ - .\n"
            "Запрещены: @ # $ % ^ & * ( ) + =\n\n"
            "Попробуйте снова:",
            parse_mode="HTML"
        )
        return

    await state.update_data(nickname=nickname)

    # Переход к соглашению
    agreement_text = f"""
⚖️ <b>Шаг 4 из 4 - ПОДТВЕРЖДЕНИЕ ПРАВИЛ</b>

━━━━━━━━━━━━━━━━━━━━━

<b>Для завершения регистрации необходимо:</b>

1️⃣ <b>ОЗНАКОМИТЬСЯ</b> с регламентом клуба
   └ Нажмите на кнопку-ссылку ниже
    
2️⃣ <b>ПОДТВЕРДИТЬ</b> свое согласие
   └ Нажмите «Я ОЗНАКОМИЛСЯ И СОГЛАШАЮСЬ»

━━━━━━━━━━━━━━━━━━━━━
🔗 <a href="{RULES_URL}">📜 ОТКРЫТЬ РЕГЛАМЕНТ ИГРЫ И ПРАВИЛА КЛУБА</a>
━━━━━━━━━━━━━━━━━━━━━

⚠️ <b>Без подтверждения согласия регистрация не будет завершена!</b>
    """

    await message.answer(
        agreement_text,
        reply_markup=get_agreement_keyboard(),
        parse_mode="HTML",
        disable_web_page_preview=True
    )
    await state.set_state(Registration.agreement)


# ============ ПОДТВЕРЖДЕНИЕ СОГЛАСИЯ ============
@dp.callback_query(F.data == "agree")
async def process_agreement(callback: types.CallbackQuery, state: FSMContext):
    """Подтверждение согласия с регламентом"""

    await state.update_data(agreed=True)
    data = await state.get_data()

    preview_text = f"""
✅ <b>ПРОВЕРЬТЕ ВВЕДЕННЫЕ ДАННЫЕ:</b>

━━━━━━━━━━━━━━━━━━━━━
👤 <b>ФИО:</b> {data.get('full_name')}
📅 <b>Дата рождения:</b> {data.get('birth_date')}
🎭 <b>Псевдоним:</b> {data.get('nickname')}
━━━━━━━━━━━━━━━━━━━━━
📋 <b>Статус согласия:</b> ✅ ПОДТВЕРЖДЕНО
━━━━━━━━━━━━━━━━━━━━━

<b>Всё верно?</b>
    """

    await callback.message.answer(
        preview_text,
        reply_markup=get_confirm_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()
    await state.set_state(Registration.confirmation)


# ============ ОТМЕНА РЕГИСТРАЦИИ ============
@dp.callback_query(F.data == "cancel")
async def cancel_registration(callback: types.CallbackQuery, state: FSMContext):
    """Отмена регистрации"""

    await state.clear()

    await callback.message.answer(
        "❌ <b>Регистрация отменена</b>\n\n"
        "Вы можете начать заново в любой момент.\n"
        "Для этого нажмите кнопку ниже 👇",
        reply_markup=get_start_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============ ПОДТВЕРЖДЕНИЕ РЕГИСТРАЦИИ ============
@dp.callback_query(F.data == "confirm")
async def confirm_registration(callback: types.CallbackQuery, state: FSMContext):
    """Финализация регистрации и сохранение в БД"""

    data = await state.get_data()

    # Сохраняем в базу данных
    success = db.add_registration(
        user_id=callback.from_user.id,
        username=callback.from_user.username,
        full_name=data.get('full_name'),
        birth_date=data.get('birth_date'),
        nickname=data.get('nickname')
    )

    if success:
        reg_time = datetime.now().strftime("%d.%m.%Y %H:%M")

        final_text = f"""
🎉 <b>РЕГИСТРАЦИЯ УСПЕШНО ЗАВЕРШЕНА!</b> 🎉

━━━━━━━━━━━━━━━━━━━━━
🏆 <b>{CLUB_NAME}</b> 
━━━━━━━━━━━━━━━━━━━━━

<b>Ваши данные:</b>
👤 <b>ФИО:</b> {data.get('full_name')}
📅 <b>Дата рождения:</b> {data.get('birth_date')}
🎭 <b>Псевдоним:</b> {data.get('nickname')}
📆 <b>Дата регистрации:</b> {reg_time}

━━━━━━━━━━━━━━━━━━━━━
✅ <b>Согласие с регламентом:</b> ПОДТВЕРЖДЕНО
━━━━━━━━━━━━━━━━━━━━━

🔔 <b>Напоминание о турнире:</b>
📅 Дата: {TOURNAMENT_DATE}
⏰ Время: {TOURNAMENT_TIME}
📍 Адрес: {TOURNAMENT_LOCATION}
💰 Бай-ин: {TOURNAMENT_BUYIN}

⚠️ <b>Не забудьте взять с собой:</b>
• Паспорт (для подтверждения возраста)
• Хорошее настроение 😊

━━━━━━━━━━━━━━━━━━━━━
🃏 <b>Желаем удачи за столами!</b> ♠️♥️♦️♣️
━━━━━━━━━━━━━━━━━━━━━
        """

        await callback.message.answer(
            final_text,
            parse_mode="HTML",
            reply_markup=get_start_keyboard()
        )

        # Уведомление всех администраторов
        for admin_id in ADMIN_IDS:
            try:
                await bot.send_message(
                    chat_id=admin_id,
                    text=f"✅ <b>НОВАЯ РЕГИСТРАЦИЯ!</b>\n\n"
                         f"👤 {data.get('full_name')}\n"
                         f"🎭 {data.get('nickname')}\n"
                         f"🆔 @{callback.from_user.username if callback.from_user.username else 'нет юзернейма'}\n"
                         f"📅 {reg_time}",
                    parse_mode="HTML"
                )
            except:
                pass

        logger.info(f"New registration: {data.get('full_name')} (@{callback.from_user.username})")

    else:
        await callback.message.answer(
            "❌ <b>Ошибка при сохранении</b>\n\n"
            "Пожалуйста, попробуйте позже или свяжитесь с администратором.\n"
            "Приносим извинения за неудобства!",
            parse_mode="HTML",
            reply_markup=get_start_keyboard()
        )

    await state.clear()
    await callback.answer()


# ============ ПРОСМОТР СВОИХ ДАННЫХ ============
@dp.callback_query(F.data == "my_data")
async def show_my_data(callback: types.CallbackQuery):
    """Показывает пользователю его регистрационные данные"""

    registration = db.get_registration(callback.from_user.id)

    if not registration:
        await callback.message.answer(
            "❌ <b>Вы ещё не зарегистрированы на турнир</b>\n\n"
            "Для участия в турнире необходимо пройти регистрацию.\n"
            "Нажмите кнопку ниже 👇",
            reply_markup=get_start_keyboard(),
            parse_mode="HTML"
        )
    else:
        # Распаковываем кортеж
        (_, _, _, full_name, birth_date, nickname, reg_date, agreed, _) = registration

        text = f"""
📋 <b>ВАША РЕГИСТРАЦИЯ:</b>

━━━━━━━━━━━━━━━━━━━━━
👤 <b>ФИО:</b> {full_name}
📅 <b>Дата рождения:</b> {birth_date}
🎭 <b>Псевдоним:</b> {nickname}
📆 <b>Дата регистрации:</b> {reg_date}
━━━━━━━━━━━━━━━━━━━━━
✅ <b>Согласие с регламентом:</b> ПОДТВЕРЖДЕНО
━━━━━━━━━━━━━━━━━━━━━

📜 <a href="{RULES_URL}">Открыть регламент клуба</a>

<b>Информация о турнире:</b>
📅 {TOURNAMENT_DATE} в {TOURNAMENT_TIME}
📍 {TOURNAMENT_LOCATION}
        """

        await callback.message.answer(
            text,
            parse_mode="HTML",
            reply_markup=get_start_keyboard(),
            disable_web_page_preview=True
        )

    await callback.answer()


# ============ АДМИН-ПАНЕЛЬ ============
@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    """Панель администратора (только для админов)"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ <b>Доступ запрещен</b>\n\nУ вас нет прав администратора.", parse_mode="HTML")
        return

    stats = db.get_all_registrations()
    is_super = is_super_admin(message.from_user.id)

    text = f"""
🔐 <b>ПАНЕЛЬ АДМИНИСТРАТОРА</b>
━━━━━━━━━━━━━━━━━━━━━

📊 <b>СТАТИСТИКА:</b>
• Всего регистраций: {len(stats)}
• Активных игроков: {len(stats)}

{'👑 <b>РОЛЬ:</b> ГЛАВНЫЙ АДМИНИСТРАТОР' if is_super else '👤 <b>РОЛЬ:</b> АДМИНИСТРАТОР'}

━━━━━━━━━━━━━━━━━━━━━
🏆 <b>ТЕКУЩАЯ ИНФОРМАЦИЯ:</b>

<b>Название клуба:</b> {CLUB_NAME}
<b>Регламент:</b> {RULES_URL[:30]}...
<b>Дата турнира:</b> {TOURNAMENT_DATE} в {TOURNAMENT_TIME}
<b>Бай-ин:</b> {TOURNAMENT_BUYIN}
<b>Место:</b> {TOURNAMENT_LOCATION}
━━━━━━━━━━━━━━━━━━━━━

<b>Выберите действие:</b>
    """

    await message.answer(
        text,
        reply_markup=get_admin_main_keyboard(is_super),
        parse_mode="HTML",
        disable_web_page_preview=True
    )


# ============ ВОЗВРАТ В ГЛАВНОЕ МЕНЮ ============
@dp.callback_query(F.data == "back_to_start")
async def back_to_start(callback: types.CallbackQuery):
    """Возврат в главное меню"""
    user_name = callback.from_user.first_name

    welcome_text = f"""
🎰 <b>ДОБРО ПОЖАЛОВАТЬ В {CLUB_NAME}!</b> 🎰

Привет, {user_name}! 👋

<b>С помощью этого бота ты можешь:</b>
✅ Зарегистрироваться на покерный турнир
✅ Ознакомиться с регламентом клуба
✅ Посмотреть свои регистрационные данные
✅ Получить информацию о ближайших турнирах

<b>Выбери действие в меню ниже:</b>
👇👇👇
    """

    await callback.message.answer(
        welcome_text,
        reply_markup=get_start_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============ МЕНЮ РЕДАКТИРОВАНИЯ ============
@dp.callback_query(F.data == "admin_edit_menu")
async def admin_edit_menu(callback: types.CallbackQuery):
    """Меню редактирования информации"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "✏️ <b>РЕДАКТИРОВАНИЕ ИНФОРМАЦИИ</b>\n\n"
        "Выберите, что хотите изменить:",
        reply_markup=get_admin_edit_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============ УПРАВЛЕНИЕ АДМИНАМИ (ТОЛЬКО ДЛЯ ГЛАВНОГО) ============
@dp.callback_query(F.data == "admin_manage")
async def admin_manage(callback: types.CallbackQuery):
    """Меню управления администраторами"""

    if not is_super_admin(callback.from_user.id):
        await callback.answer("⛔ Только главный администратор может управлять админами!", show_alert=True)
        return

    await callback.message.answer(
        "👥 <b>УПРАВЛЕНИЕ АДМИНИСТРАТОРАМИ</b>\n\n"
        "Здесь вы можете добавлять или удалять администраторов бота.",
        reply_markup=get_admin_management_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============ СПИСОК АДМИНОВ ============
@dp.callback_query(F.data == "admin_list_admins")
async def admin_list_admins(callback: types.CallbackQuery):
    """Показывает список всех администраторов"""

    if not is_super_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    admins = load_admins()

    text = "👥 <b>СПИСОК АДМИНИСТРАТОРОВ:</b>\n\n"
    text += f"👑 <b>Главный админ:</b> {SUPER_ADMIN_ID}\n\n"
    text += "<b>Администраторы:</b>\n"

    if admins:
        for i, admin_id in enumerate(admins, 1):
            if admin_id != SUPER_ADMIN_ID:
                text += f"{i}. <code>{admin_id}</code>\n"
    else:
        text += "Нет других администраторов\n"

    text += f"\nВсего админов: {len(admins) + 1}"

    await callback.message.answer(
        text,
        parse_mode="HTML",
        reply_markup=get_admin_management_keyboard()
    )
    await callback.answer()


# ============ ДОБАВЛЕНИЕ АДМИНА ============
@dp.callback_query(F.data == "admin_add")
async def admin_add(callback: types.CallbackQuery, state: FSMContext):
    """Начало процесса добавления администратора"""

    if not is_super_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "➕ <b>ДОБАВЛЕНИЕ АДМИНИСТРАТОРА</b>\n\n"
        "Введите Telegram ID пользователя, которого хотите сделать администратором:\n\n"
        "<i>Как узнать ID:\n"
        "1. Пользователь должен написать боту @userinfobot\n"
        "2. Бот пришлет число - это и есть ID</i>\n\n"
        "Или отправьте /cancel для отмены",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminManagement.waiting_for_new_admin_id)
    await callback.answer()


@dp.message(AdminManagement.waiting_for_new_admin_id)
async def process_add_admin(message: types.Message, state: FSMContext):
    """Обработка добавления нового админа"""

    if not is_super_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    try:
        new_admin_id = int(message.text.strip())

        if new_admin_id == SUPER_ADMIN_ID:
            await message.answer(
                "❌ Этот пользователь уже является главным администратором!",
                reply_markup=get_admin_management_keyboard()
            )
        elif add_admin(new_admin_id):
            refresh_admins()  # Обновляем глобальную переменную
            await message.answer(
                f"✅ <b>Администратор успешно добавлен!</b>\n\n"
                f"ID: <code>{new_admin_id}</code>\n\n"
                f"Теперь этот пользователь имеет права администратора.",
                parse_mode="HTML",
                reply_markup=get_admin_management_keyboard()
            )

            # Отправляем уведомление новому админу
            try:
                await bot.send_message(
                    chat_id=new_admin_id,
                    text=f"🎉 <b>Поздравляем!</b>\n\n"
                         f"Вы были назначены администратором бота {CLUB_NAME}.\n\n"
                         f"Теперь вам доступна команда /admin",
                    parse_mode="HTML"
                )
            except:
                pass

        else:
            await message.answer(
                "❌ Этот пользователь уже является администратором!",
                reply_markup=get_admin_management_keyboard()
            )

    except ValueError:
        await message.answer(
            "❌ Неверный формат ID. ID должен быть числом.\n"
            "Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    await state.clear()


# ============ УДАЛЕНИЕ АДМИНА ============
@dp.callback_query(F.data == "admin_remove")
async def admin_remove(callback: types.CallbackQuery, state: FSMContext):
    """Начало процесса удаления администратора"""

    if not is_super_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    admins = load_admins()
    admins_list = "\n".join([f"• <code>{admin_id}</code>" for admin_id in admins if admin_id != SUPER_ADMIN_ID])

    if not admins:
        admins_list = "Нет других администраторов"

    await callback.message.answer(
        "➖ <b>УДАЛЕНИЕ АДМИНИСТРАТОРА</b>\n\n"
        f"<b>Текущие администраторы:</b>\n{admins_list}\n\n"
        "Введите Telegram ID администратора, которого хотите удалить:\n\n"
        "<i>Внимание: главный администратор не может быть удален!</i>",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminManagement.waiting_for_remove_admin_id)
    await callback.answer()


@dp.message(AdminManagement.waiting_for_remove_admin_id)
async def process_remove_admin(message: types.Message, state: FSMContext):
    """Обработка удаления админа"""

    if not is_super_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    try:
        remove_id = int(message.text.strip())

        if remove_id == SUPER_ADMIN_ID:
            await message.answer(
                "❌ Невозможно удалить главного администратора!",
                reply_markup=get_admin_management_keyboard()
            )
        elif remove_admin(remove_id):
            refresh_admins()  # Обновляем глобальную переменную
            await message.answer(
                f"✅ <b>Администратор успешно удален!</b>\n\n"
                f"ID: <code>{remove_id}</code>\n\n"
                f"Пользователь больше не имеет прав администратора.",
                parse_mode="HTML",
                reply_markup=get_admin_management_keyboard()
            )

            # Отправляем уведомление бывшему админу
            try:
                await bot.send_message(
                    chat_id=remove_id,
                    text=f"📋 <b>Уведомление</b>\n\n"
                         f"Ваши права администратора бота {CLUB_NAME} были отозваны.",
                    parse_mode="HTML"
                )
            except:
                pass

        else:
            await message.answer(
                "❌ Пользователь с таким ID не является администратором!",
                reply_markup=get_admin_management_keyboard()
            )

    except ValueError:
        await message.answer(
            "❌ Неверный формат ID. ID должен быть числом.\n"
            "Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    await state.clear()


# ============ РЕДАКТИРОВАНИЕ НАЗВАНИЯ КЛУБА ============
@dp.callback_query(F.data == "admin_edit_club_name")
async def admin_edit_club_name(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование названия клуба"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "🏆 <b>ИЗМЕНЕНИЕ НАЗВАНИЯ КЛУБА</b>\n\n"
        f"Текущее название: <b>{CLUB_NAME}</b>\n\n"
        "Введите новое название клуба:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_club_name)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_club_name)
async def process_new_club_name(message: types.Message, state: FSMContext):
    """Обработка нового названия клуба"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_name = message.text.strip()

    if len(new_name) < 3:
        await message.answer(
            "❌ Название слишком короткое. Минимум 3 символа.\n"
            "Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новое название
    update_club_info(club_name=new_name)

    await message.answer(
        "✅ <b>Название клуба успешно обновлено!</b>\n\n"
        f"Новое название: <b>{new_name}</b>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ РЕДАКТИРОВАНИЕ ССЫЛКИ НА РЕГЛАМЕНТ ============
@dp.callback_query(F.data == "admin_edit_rules")
async def admin_edit_rules(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование ссылки на регламент"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "🔗 <b>ИЗМЕНЕНИЕ ССЫЛКИ НА РЕГЛАМЕНТ</b>\n\n"
        f"Текущая ссылка:\n<code>{RULES_URL}</code>\n\n"
        "Введите новую ссылку на регламент:\n"
        "<i>(Должна начинаться с http:// или https://)</i>",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_rules_url)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_rules_url)
async def process_new_rules_url(message: types.Message, state: FSMContext):
    """Обработка новой ссылки на регламент"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_url = message.text.strip()

    if not (new_url.startswith('http://') or new_url.startswith('https://')):
        await message.answer(
            "❌ Ссылка должна начинаться с http:// или https://\n"
            "Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новую ссылку
    update_club_info(rules_url=new_url)

    await message.answer(
        "✅ <b>Ссылка на регламент успешно обновлена!</b>\n\n"
        f"Новая ссылка:\n<code>{new_url}</code>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ РЕДАКТИРОВАНИЕ ДАТЫ ТУРНИРА ============
@dp.callback_query(F.data == "admin_edit_date")
async def admin_edit_date(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование даты турнира"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "📅 <b>ИЗМЕНЕНИЕ ДАТЫ ТУРНИРА</b>\n\n"
        f"Текущая дата: <b>{TOURNAMENT_DATE}</b>\n\n"
        "Введите новую дату турнира:\n"
        "<i>Пример: 20 апреля 2024</i>",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_tournament_date)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_tournament_date)
async def process_new_date(message: types.Message, state: FSMContext):
    """Обработка новой даты турнира"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_date = message.text.strip()

    if len(new_date) < 5:
        await message.answer(
            "❌ Слишком короткая дата. Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новую дату
    update_club_info(tournament_date=new_date)

    await message.answer(
        "✅ <b>Дата турнира успешно обновлена!</b>\n\n"
        f"Новая дата: <b>{new_date}</b>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ РЕДАКТИРОВАНИЕ ВРЕМЕНИ ТУРНИРА ============
@dp.callback_query(F.data == "admin_edit_time")
async def admin_edit_time(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование времени турнира"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "⏰ <b>ИЗМЕНЕНИЕ ВРЕМЕНИ ТУРНИРА</b>\n\n"
        f"Текущее время: <b>{TOURNAMENT_TIME}</b>\n\n"
        "Введите новое время турнира:\n"
        "<i>Пример: 20:00</i>",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_tournament_time)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_tournament_time)
async def process_new_time(message: types.Message, state: FSMContext):
    """Обработка нового времени турнира"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_time = message.text.strip()

    if ':' not in new_time:
        await message.answer(
            "❌ Неверный формат времени. Используйте ЧЧ:ММ\n"
            "Пример: 19:30",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новое время
    update_club_info(tournament_time=new_time)

    await message.answer(
        "✅ <b>Время турнира успешно обновлено!</b>\n\n"
        f"Новое время: <b>{new_time}</b>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ РЕДАКТИРОВАНИЕ БАЙ-ИНА ============
@dp.callback_query(F.data == "admin_edit_buyin")
async def admin_edit_buyin(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование бай-ина"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "💰 <b>ИЗМЕНЕНИЕ БАЙ-ИНА</b>\n\n"
        f"Текущий бай-ин: <b>{TOURNAMENT_BUYIN}</b>\n\n"
        "Введите новый бай-ин:\n"
        "<i>Пример: 2500₽ или 30$</i>",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_buyin)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_buyin)
async def process_new_buyin(message: types.Message, state: FSMContext):
    """Обработка нового бай-ина"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_buyin = message.text.strip()

    if len(new_buyin) < 2:
        await message.answer(
            "❌ Слишком короткое значение. Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новый бай-ин
    update_club_info(tournament_buyin=new_buyin)

    await message.answer(
        "✅ <b>Бай-ин успешно обновлен!</b>\n\n"
        f"Новый бай-ин: <b>{new_buyin}</b>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ РЕДАКТИРОВАНИЕ МЕСТА ПРОВЕДЕНИЯ ============
@dp.callback_query(F.data == "admin_edit_location")
async def admin_edit_location(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование места проведения"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "📍 <b>ИЗМЕНЕНИЕ МЕСТА ПРОВЕДЕНИЯ</b>\n\n"
        f"Текущее место: <b>{TOURNAMENT_LOCATION}</b>\n\n"
        "Введите новое место проведения турнира:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_location)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_location)
async def process_new_location(message: types.Message, state: FSMContext):
    """Обработка нового места проведения"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_location = message.text.strip()

    if len(new_location) < 5:
        await message.answer(
            "❌ Слишком короткое название. Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новое место
    update_club_info(tournament_location=new_location)

    await message.answer(
        "✅ <b>Место проведения успешно обновлено!</b>\n\n"
        f"Новое место: <b>{new_location}</b>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ РЕДАКТИРОВАНИЕ ОПИСАНИЯ КЛУБА ============
@dp.callback_query(F.data == "admin_edit_description")
async def admin_edit_description(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование описания клуба"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "📝 <b>ИЗМЕНЕНИЕ ОПИСАНИЯ КЛУБА</b>\n\n"
        f"Текущее описание:\n<i>{CLUB_DESCRIPTION}</i>\n\n"
        "Введите новое описание клуба:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_description)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_description)
async def process_new_description(message: types.Message, state: FSMContext):
    """Обработка нового описания клуба"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_description = message.text.strip()

    if len(new_description) < 10:
        await message.answer(
            "❌ Слишком короткое описание. Минимум 10 символов.\n"
            "Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новое описание
    update_club_info(club_description=new_description)

    await message.answer(
        "✅ <b>Описание клуба успешно обновлено!</b>\n\n"
        f"Новое описание:\n<i>{new_description}</i>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ РЕДАКТИРОВАНИЕ КОНТАКТНОЙ ИНФОРМАЦИИ ============
@dp.callback_query(F.data == "admin_edit_contact")
async def admin_edit_contact(callback: types.CallbackQuery, state: FSMContext):
    """Редактирование контактной информации"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    await callback.message.answer(
        "📞 <b>ИЗМЕНЕНИЕ КОНТАКТНОЙ ИНФОРМАЦИИ</b>\n\n"
        f"Текущие контакты: <b>{CONTACT_INFO}</b>\n\n"
        "Введите новые контактные данные:\n"
        "<i>Пример: @club_admin или +7 (999) 123-45-67</i>",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(AdminEdit.waiting_for_contact)
    await callback.answer()


@dp.message(AdminEdit.waiting_for_contact)
async def process_new_contact(message: types.Message, state: FSMContext):
    """Обработка новой контактной информации"""

    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещен")
        await state.clear()
        return

    new_contact = message.text.strip()

    if len(new_contact) < 3:
        await message.answer(
            "❌ Слишком короткие контактные данные. Попробуйте снова:",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Сохраняем новые контакты
    update_club_info(contact_info=new_contact)

    await message.answer(
        "✅ <b>Контактная информация успешно обновлена!</b>\n\n"
        f"Новые контакты: <b>{new_contact}</b>",
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await state.clear()


# ============ ВОЗВРАТ В АДМИН-ПАНЕЛЬ ============
@dp.callback_query(F.data == "admin_back")
async def admin_back(callback: types.CallbackQuery):
    """Возврат в главное меню админ-панели"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    stats = db.get_all_registrations()
    is_super = is_super_admin(callback.from_user.id)

    text = f"""
🔐 <b>ПАНЕЛЬ АДМИНИСТРАТОРА</b>
━━━━━━━━━━━━━━━━━━━━━

📊 <b>СТАТИСТИКА:</b>
• Всего регистраций: {len(stats)}

{'👑 <b>РОЛЬ:</b> ГЛАВНЫЙ АДМИНИСТРАТОР' if is_super else '👤 <b>РОЛЬ:</b> АДМИНИСТРАТОР'}

━━━━━━━━━━━━━━━━━━━━━
🏆 <b>ТЕКУЩАЯ ИНФОРМАЦИЯ:</b>

<b>Название клуба:</b> {CLUB_NAME}
<b>Регламент:</b> {RULES_URL[:30]}...
<b>Дата турнира:</b> {TOURNAMENT_DATE} в {TOURNAMENT_TIME}
<b>Бай-ин:</b> {TOURNAMENT_BUYIN}
<b>Место:</b> {TOURNAMENT_LOCATION}
━━━━━━━━━━━━━━━━━━━━━
    """

    await callback.message.answer(
        text,
        reply_markup=get_admin_main_keyboard(is_super),
        parse_mode="HTML",
        disable_web_page_preview=True
    )
    await callback.answer()


# ============ ОТМЕНА РЕДАКТИРОВАНИЯ ============
@dp.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback: types.CallbackQuery, state: FSMContext):
    """Отмена редактирования"""

    await state.clear()
    await callback.message.answer(
        "❌ Редактирование отменено",
        reply_markup=get_admin_back_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ============ СПИСОК ВСЕХ РЕГИСТРАЦИЙ (АДМИН) ============
@dp.callback_query(F.data == "admin_list")
async def admin_list(callback: types.CallbackQuery):
    """Показывает список всех зарегистрированных игроков"""

    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ запрещен", show_alert=True)
        return

    registrations = db.get_all_registrations()

    if not registrations:
        await callback.message.answer(
            "📭 <b>Нет зарегистрированных игроков</b>\n\n"
            "Пока никто не зарегистрировался на турнир.",
            parse_mode="HTML",
            reply_markup=get_admin_back_keyboard()
        )
        await callback.answer()
        return

    text = "📋 <b>ВСЕ РЕГИСТРАЦИИ:</b>\n\n"
    text += "━━━━━━━━━━━━━━━━━━━━━\n"

    for i, reg in enumerate(registrations[:15], 1):
        (_, user_id, username, full_name, birth_date, nickname, reg_date, _, _) = reg

        text += f"<b>{i}.</b> {full_name}\n"
        text += f"   🎭 {nickname}\n"
        text += f"   📅 {reg_date}\n"
        text += f"   🆔 @{username if username else 'нет'}\n"
        text += f"   🔢 ID: <code>{user_id}</code>\n"
        text += "━━━━━━━━━━━━━━━━━━━━━\n"

    text += f"\n<i>Всего записей: {len(registrations)}</i>"
    text += f"\n<i>Показано: {min(15, len(registrations))}</i>"

    await callback.message.answer(
        text,
        parse_mode="HTML",
        reply_markup=get_admin_back_keyboard()
    )
    await callback.answer()


# ============ ЭКСПОРТ В ТЕКСТОВЫЙ ФАЙЛ (АДМИН) ============
@dp.message(Command("export"))
@dp.callback_query(F.data == "admin_export")
async def export_registrations(message_or_callback):
    """Экспорт всех регистраций в текстовый файл (только для админов)"""

    # Определяем, откуда пришел вызов
    if isinstance(message_or_callback, types.CallbackQuery):
        callback = message_or_callback
        message = callback.message
        user_id = callback.from_user.id
        await callback.answer()
    else:
        message = message_or_callback
        user_id = message.from_user.id

    if not is_admin(user_id):
        await message.answer("⛔ Доступ запрещен", parse_mode="HTML")
        return

    registrations = db.get_all_registrations()

    if not registrations:
        await message.answer("📭 Нет зарегистрированных игроков")
        return

    # Формируем текст для файла
    export_text = f"РЕГИСТРАЦИИ НА ТУРНИР {CLUB_NAME}\n"
    export_text += f"Дата экспорта: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
    export_text += "=" * 50 + "\n\n"

    for i, reg in enumerate(registrations, 1):
        (_, user_id, username, full_name, birth_date, nickname, reg_date, _, _) = reg
        export_text += f"{i}. {full_name}\n"
        export_text += f"   Ник: {nickname}\n"
        export_text += f"   Дата рождения: {birth_date}\n"
        export_text += f"   Дата регистрации: {reg_date}\n"
        export_text += f"   Telegram: @{username if username else 'нет'}\n"
        export_text += f"   ID: {user_id}\n"
        export_text += "-" * 30 + "\n\n"

    # Сохраняем во временный файл
    filename = f"registrations_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(export_text)

    # Отправляем файл
    with open(filename, 'rb') as f:
        await message.answer_document(
            types.BufferedInputFile(
                f.read(),
                filename=filename
            ),
            caption=f"📊 Экспорт регистраций ({len(registrations)} игроков)"
        )

    logger.info(f"Admin @{message.from_user.username} exported {len(registrations)} registrations")


# ============ КОМАНДА /help ============
@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    """Справка по командам бота"""

    help_text = f"""
❓ <b>ПОМОЩЬ ПО БОТУ {CLUB_NAME}</b>

━━━━━━━━━━━━━━━━━━━━━
<b>📌 ОСНОВНЫЕ КОМАНДЫ:</b>

/start - Запустить бота и открыть меню
/help  - Показать эту справку

━━━━━━━━━━━━━━━━━━━━━
<b>🎯 ВОЗМОЖНОСТИ БОТА:</b>

✅ <b>Регистрация на турнир</b>
   • Заполнение анкеты
   • Подтверждение возраста
   • Выбор покерного ника
   • Согласие с регламентом

✅ <b>Личный кабинет</b>
   • Просмотр своих данных
   • Информация о турнире

✅ <b>Информация</b>
   • Даты турниров
   • Правила клуба
   • Контактные данные

━━━━━━━━━━━━━━━━━━━━━
<b>👨‍💼 АДМИН-КОМАНДЫ:</b>
(только для администраторов)

/admin  - Панель администратора
/export - Выгрузить список игроков

━━━━━━━━━━━━━━━━━━━━━
📞 <b>Контакты:</b> {CONTACT_INFO}

🃏 <b>Удачи за столами!</b> ♠️♥️♦️♣️
    """

    await message.answer(
        help_text,
        parse_mode="HTML",
        disable_web_page_preview=True
    )


# ============ ОБРАБОТКА НЕИЗВЕСТНЫХ КОМАНД ============
@dp.message()
async def handle_unknown(message: types.Message):
    """Обработка любых других сообщений"""

    await message.answer(
        "❓ <b>Я не понимаю эту команду</b>\n\n"
        "Пожалуйста, используйте кнопки меню или команду /help",
        parse_mode="HTML",
        reply_markup=get_start_keyboard()
    )


# ============ ЗАПУСК БОТА ============
async def main():
    """Главная функция запуска бота"""

    logger.info(f"Бот {CLUB_NAME} запускается...")
    logger.info(f"Токен: {BOT_TOKEN[:10]}...")
    logger.info(f"Главный админ: {SUPER_ADMIN_ID}")
    logger.info(f"Админы: {ADMIN_IDS}")

    try:
        # Пропускаем накопившиеся обновления и запускаем бота
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")
    finally:
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")