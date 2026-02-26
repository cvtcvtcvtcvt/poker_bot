"""
Клавиатуры для бота - полная версия с управлением админами
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import RULES_URL


# ============ ОСНОВНЫЕ КЛАВИАТУРЫ ============
def get_start_keyboard():
    """Главное меню для всех пользователей"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="📝 ЗАРЕГИСТРИРОВАТЬСЯ НА ТУРНИР",
        callback_data="register"
    ))
    builder.add(InlineKeyboardButton(
        text="ℹ️ О КЛУБЕ",
        callback_data="about"
    ))
    builder.add(InlineKeyboardButton(
        text="📋 МОИ ДАННЫЕ",
        callback_data="my_data"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_agreement_keyboard():
    """Клавиатура для согласия с регламентом"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(
        text="📜 РЕГЛАМЕНТ ИГРЫ И ПРАВИЛА КЛУБА",
        url=RULES_URL
    ))
    builder.row(InlineKeyboardButton(
        text="✅ Я ОЗНАКОМИЛСЯ И СОГЛАШАЮСЬ",
        callback_data="agree"
    ))
    builder.row(InlineKeyboardButton(
        text="❌ ОТМЕНИТЬ",
        callback_data="cancel"
    ))
    return builder.as_markup()


def get_confirm_keyboard():
    """Клавиатура подтверждения регистрации"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="✅ ВСЁ ВЕРНО, ЗАВЕРШИТЬ РЕГИСТРАЦИЮ",
        callback_data="confirm"
    ))
    builder.add(InlineKeyboardButton(
        text="✏️ ЗАПОЛНИТЬ ЗАНОВО",
        callback_data="register"
    ))
    builder.adjust(1)
    return builder.as_markup()


# ============ АДМИН-КЛАВИАТУРЫ ============
def get_admin_main_keyboard(is_super_admin=False):
    """Главное меню админ-панели"""
    builder = InlineKeyboardBuilder()

    # Общие для всех админов функции
    builder.add(InlineKeyboardButton(
        text="📊 ПОКАЗАТЬ ВСЕХ УЧАСТНИКОВ",
        callback_data="admin_list"
    ))
    builder.add(InlineKeyboardButton(
        text="✏️ РЕДАКТИРОВАТЬ ИНФОРМАЦИЮ",
        callback_data="admin_edit_menu"
    ))
    builder.add(InlineKeyboardButton(
        text="📎 ЭКСПОРТ В TXT",
        callback_data="admin_export"
    ))

    # Функции только для главного админа
    if is_super_admin:
        builder.add(InlineKeyboardButton(
            text="👥 УПРАВЛЕНИЕ АДМИНАМИ",
            callback_data="admin_manage"
        ))

    builder.add(InlineKeyboardButton(
        text="🔄 В ГЛАВНОЕ МЕНЮ",
        callback_data="back_to_start"
    ))

    builder.adjust(1)
    return builder.as_markup()


def get_admin_edit_keyboard():
    """Меню редактирования информации клуба"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="🏆 НАЗВАНИЕ КЛУБА",
        callback_data="admin_edit_club_name"
    ))
    builder.add(InlineKeyboardButton(
        text="🔗 ССЫЛКА НА РЕГЛАМЕНТ",
        callback_data="admin_edit_rules"
    ))
    builder.add(InlineKeyboardButton(
        text="📅 ДАТА ТУРНИРА",
        callback_data="admin_edit_date"
    ))
    builder.add(InlineKeyboardButton(
        text="⏰ ВРЕМЯ ТУРНИРА",
        callback_data="admin_edit_time"
    ))
    builder.add(InlineKeyboardButton(
        text="💰 БАЙ-ИН",
        callback_data="admin_edit_buyin"
    ))
    builder.add(InlineKeyboardButton(
        text="📍 МЕСТО ПРОВЕДЕНИЯ",
        callback_data="admin_edit_location"
    ))
    builder.add(InlineKeyboardButton(
        text="📝 ОПИСАНИЕ КЛУБА",
        callback_data="admin_edit_description"
    ))
    builder.add(InlineKeyboardButton(
        text="📞 КОНТАКТЫ",
        callback_data="admin_edit_contact"
    ))
    builder.add(InlineKeyboardButton(
        text="◀️ НАЗАД",
        callback_data="admin_back"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_admin_management_keyboard():
    """Меню управления администраторами (только для главного админа)"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="➕ ДОБАВИТЬ АДМИНА",
        callback_data="admin_add"
    ))
    builder.add(InlineKeyboardButton(
        text="➖ УДАЛИТЬ АДМИНА",
        callback_data="admin_remove"
    ))
    builder.add(InlineKeyboardButton(
        text="📋 СПИСОК АДМИНОВ",
        callback_data="admin_list_admins"
    ))
    builder.add(InlineKeyboardButton(
        text="◀️ НАЗАД",
        callback_data="admin_back"
    ))
    builder.adjust(1)
    return builder.as_markup()


def get_admin_back_keyboard():
    """Кнопка возврата в админ-панель"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="◀️ В АДМИН-ПАНЕЛЬ",
        callback_data="admin_back"
    ))
    return builder.as_markup()


def get_cancel_keyboard():
    """Кнопка отмены действия"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="❌ ОТМЕНИТЬ",
        callback_data="admin_cancel"
    ))
    return builder.as_markup()


def get_confirmation_keyboard(action, user_id):
    """Клавиатура подтверждения для удаления админа"""
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(
        text="✅ ПОДТВЕРДИТЬ",
        callback_data=f"confirm_remove_{user_id}"
    ))
    builder.add(InlineKeyboardButton(
        text="❌ ОТМЕНИТЬ",
        callback_data="admin_cancel"
    ))
    builder.adjust(1)
    return builder.as_markup()