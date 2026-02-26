"""
Файл конфигурации бота
С поддержкой главного админа и управлением администраторами
"""

import json
import os

# ============ ФАЙЛЫ ДЛЯ ХРАНЕНИЯ НАСТРОЕК ============
CONFIG_FILE = "bot_settings.json"
ADMINS_FILE = "bot_admins.json"

# ============ НАСТРОЙКИ ПО УМОЛЧАНИЮ ============
DEFAULT_SETTINGS = {
    "club_name": "SNAP DONK POKER KLUB",
    "rules_url": "https://telegra.ph/Reglament-pokernogo-kluba-SNAP-DONK-01-01",
    "tournament_date": "15 марта 2024",
    "tournament_time": "19:00",
    "tournament_buyin": "2000₽",
    "tournament_location": "ул. Покерная, д. 1",
    "club_description": "Лучший покерный клуб в городе!",
    "contact_info": "@club_administrator"
}

# ============ НАСТРОЙКА АДМИНОВ ============
# 🔴 ВСТАВЬТЕ СВОЙ TELEGRAM ID СЮДА!
SUPER_ADMIN_ID = 1043425588   # ЗАМЕНИТЕ НА СВОЙ ID!

def load_admins():
    """Загружает список админов из JSON файла"""
    if os.path.exists(ADMINS_FILE):
        try:
            with open(ADMINS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("admins", [])
        except:
            return [SUPER_ADMIN_ID]
    else:
        # Создаем файл с главным админом
        save_admins([SUPER_ADMIN_ID])
        return [SUPER_ADMIN_ID]

def save_admins(admin_list):
    """Сохраняет список админов в JSON файл"""
    with open(ADMINS_FILE, 'w', encoding='utf-8') as f:
        json.dump({"admins": admin_list}, f, ensure_ascii=False, indent=4)

def add_admin(user_id):
    """Добавляет нового админа"""
    admins = load_admins()
    if user_id not in admins and user_id != SUPER_ADMIN_ID:
        admins.append(user_id)
        save_admins(admins)
        return True
    return False

def remove_admin(user_id):
    """Удаляет админа (нельзя удалить главного админа)"""
    if user_id == SUPER_ADMIN_ID:
        return False  # Нельзя удалить главного админа
    admins = load_admins()
    if user_id in admins:
        admins.remove(user_id)
        save_admins(admins)
        return True
    return False

def is_admin(user_id):
    """Проверяет, является ли пользователь админом"""
    return user_id == SUPER_ADMIN_ID or user_id in load_admins()

def is_super_admin(user_id):
    """Проверяет, является ли пользователь главным админом"""
    return user_id == SUPER_ADMIN_ID

# ============ ЗАГРУЗКА НАСТРОЕК КЛУБА ============
def load_settings():
    """Загружает настройки из JSON файла"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return DEFAULT_SETTINGS.copy()
    else:
        # Создаем файл с настройками по умолчанию
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()

def save_settings(settings):
    """Сохраняет настройки в JSON файл"""
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, ensure_ascii=False, indent=4)

# ============ ТЕКУЩИЕ НАСТРОЙКИ ============
_settings = load_settings()

CLUB_NAME = _settings["club_name"]
RULES_URL = _settings["rules_url"]
TOURNAMENT_DATE = _settings["tournament_date"]
TOURNAMENT_TIME = _settings["tournament_time"]
TOURNAMENT_BUYIN = _settings["tournament_buyin"]
TOURNAMENT_LOCATION = _settings["tournament_location"]
CLUB_DESCRIPTION = _settings["club_description"]
CONTACT_INFO = _settings["contact_info"]

# ============ ТЕКУЩИЕ АДМИНЫ ============
ADMIN_IDS = load_admins()

# ============ ТОКЕН БОТА ============
# 🔴 ВСТАВЬТЕ СВОЙ ТОКЕН!
BOT_TOKEN = "8571811213:AAHBHcOZXlf0uB6_biyA2fIWp2YIEnA6JL8"  # ЗАМЕНИТЕ!

# ============ ФУНКЦИИ ДЛЯ ОБНОВЛЕНИЯ НАСТРОЕК ============
def update_club_info(**kwargs):
    """Обновляет информацию о клубе"""
    settings = load_settings()
    for key, value in kwargs.items():
        if key in settings:
            settings[key] = value
    save_settings(settings)

    # Обновляем глобальные переменные
    global CLUB_NAME, RULES_URL, TOURNAMENT_DATE, TOURNAMENT_TIME
    global TOURNAMENT_BUYIN, TOURNAMENT_LOCATION, CLUB_DESCRIPTION, CONTACT_INFO

    CLUB_NAME = settings["club_name"]
    RULES_URL = settings["rules_url"]
    TOURNAMENT_DATE = settings["tournament_date"]
    TOURNAMENT_TIME = settings["tournament_time"]
    TOURNAMENT_BUYIN = settings["tournament_buyin"]
    TOURNAMENT_LOCATION = settings["tournament_location"]
    CLUB_DESCRIPTION = settings["club_description"]
    CONTACT_INFO = settings["contact_info"]

    return settings

def refresh_admins():
    """Обновляет глобальную переменную ADMIN_IDS"""
    global ADMIN_IDS
    ADMIN_IDS = load_admins()
    return ADMIN_IDS