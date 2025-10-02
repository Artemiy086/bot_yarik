from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram import types

# ============================================================================
# ГЛАВНОЕ МЕНЮ
# ============================================================================

def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню бота"""
    builder = InlineKeyboardBuilder()
    
    builder.row(types.InlineKeyboardButton(text="📈 Заказать ПФ", callback_data="order_pf"))
    builder.row(types.InlineKeyboardButton(text="📦 Купить базу поставщиков", callback_data="buy_database"))
    builder.row(types.InlineKeyboardButton(text="🤖 Авитоменеджер ИИ", callback_data="avito_ii"))
    builder.row(types.InlineKeyboardButton(text="💰 Кошелек", callback_data="wallet"))
    builder.row(types.InlineKeyboardButton(text="👤 Личный кабинет", callback_data="personal_account"))
    builder.row(types.InlineKeyboardButton(text="🔗 Моя рефка", callback_data="my_referral"))
    builder.row(types.InlineKeyboardButton(text="⭐ Отзывы", url="https://t.me/sergin_otz"))
    builder.row(types.InlineKeyboardButton(text="💬 Поддержка", url="https://t.me/sergin_official"))
    
    return builder.as_markup()

# ============================================================================
# ПЛАТЕЖИ
# ============================================================================

def get_payment_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для оплаты"""
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="💳 Оплатить", pay=True))
    builder.row(types.InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_payment"))
    return builder.as_markup()

# ============================================================================
# ЗАКАЗ ПФ - ВЫБОР ПЕРИОДА
# ============================================================================

def get_period_selection_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора периода для заказа ПФ"""
    builder = InlineKeyboardBuilder()
    
    # Новые варианты: 1 день, 3 дня, 7 дней
    builder.row(
        types.InlineKeyboardButton(text="📅 1 день", callback_data="period_1"),
        types.InlineKeyboardButton(text="📅 3 дня", callback_data="period_3"),
        types.InlineKeyboardButton(text="📅 7 дней", callback_data="period_7")
    )
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
    
    return builder.as_markup()

# Функция удалена - кастомные периоды больше не поддерживаются

# ============================================================================
# ЗАКАЗ ПФ - ВЫБОР КОЛИЧЕСТВА ПФ
# ============================================================================

def get_pf_count_selection_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора количества ПФ"""
    builder = InlineKeyboardBuilder()
    
    # Новые варианты: 15, 30, 50 ПФ
    builder.row(
        types.InlineKeyboardButton(text="📊 15 ПФ", callback_data="pf_15"),
        types.InlineKeyboardButton(text="📊 30 ПФ", callback_data="pf_30"),
        types.InlineKeyboardButton(text="📊 50 ПФ", callback_data="pf_50")
    )
    
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
    
    return builder.as_markup()

# Функция удалена - кастомные ПФ больше не поддерживаются

# ============================================================================
# ЗАКАЗ ПФ - ВВОД ССЫЛОК
# ============================================================================

def get_links_input_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для ввода ссылок"""
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
    return builder.as_markup()

# ============================================================================
# ПРОФИЛЬ
# ============================================================================

def get_profile_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура профиля"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(
        text="✏️ Изменить данные",
        callback_data="change_profile_ikb"
    ))
    builder.row(InlineKeyboardButton(
        text="🔄 Обновить профиль",
        callback_data="refresh_profile"
    ))
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_profile"))

    return builder.as_markup()

def get_profile_update_cancel_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой отмены для обновления профиля"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_profile_update"))
    return builder.as_markup()

# ============================================================================
# ОБЩИЕ КЛАВИАТУРЫ
# ============================================================================

def get_back_to_menu_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой возврата в главное меню"""
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
    return builder.as_markup()

def get_back_to_menu_from_profile_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой возврата в главное меню из профиля"""
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
    return builder.as_markup()
