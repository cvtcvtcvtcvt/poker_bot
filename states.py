"""
Состояния регистрации и админ-панели
С поддержкой управления админами
"""

from aiogram.fsm.state import State, StatesGroup

class Registration(StatesGroup):
    """Состояния для регистрации пользователей"""
    full_name = State()
    birth_date = State()
    nickname = State()
    agreement = State()
    confirmation = State()

class AdminEdit(StatesGroup):
    """Состояния для редактирования информации клуба"""
    waiting_for_club_name = State()
    waiting_for_rules_url = State()
    waiting_for_tournament_date = State()
    waiting_for_tournament_time = State()
    waiting_for_buyin = State()
    waiting_for_location = State()
    waiting_for_description = State()
    waiting_for_contact = State()
    waiting_for_admin_action = State()

class AdminManagement(StatesGroup):
    """Состояния для управления администраторами"""
    waiting_for_new_admin_id = State()
    waiting_for_remove_admin_id = State()
    waiting_for_confirmation = State()