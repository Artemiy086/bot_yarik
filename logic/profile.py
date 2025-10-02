from aiogram.filters.command import Command
from aiogram import types, Router, F
from main import db
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, CallbackQuery
from logic.ikb import (
    get_profile_keyboard,
    get_back_to_menu_from_profile_keyboard
)
from utils.logger import setup_logger, log_user_action, log_error
from aiogram.exceptions import TelegramBadRequest

logger = setup_logger("profile_module")

router_profile = Router()

@router_profile.callback_query(F.data == "personal_account")
async def profile(callback: CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "profile_viewed")
        
        user = await db.get_user_by_id(user_id)
        
        if not user:
            await callback.answer("❌ Пользователь не найден", show_alert=True)
            log_user_action(logger, user_id, "profile_error", "user_not_found")
            return
        
        # Получаем реферальную информацию (с проверкой на существование колонки)
        try:
            referral_earnings = await db.get_referral_earnings(user_id)
        except Exception:
            # Если колонка не существует, используем 0
            referral_earnings = 0
        
        # Формируем сообщение профиля
        profile_text = f"👤 **Ваш профиль**\n\n"
        profile_text += f"🆔 **ID:** `{user_id}`\n"
        profile_text += f"👤 **Имя:** {user['first_name']}\n"
        profile_text += f"📊 **Статус:** {'Активен' if user['status'] == 1 else 'Неактивен'}\n"
        profile_text += f"💰 **Баланс кошелька:** {user.get('wallet', 0) / 100:.2f} ₽\n\n"
        profile_text += f"🎯 **Реферальная программа:**\n"
        profile_text += f"👥 **Приглашено пользователей:** {user['referrals_count']}\n"
        profile_text += f"💎 **Заработано с рефералов:** {referral_earnings / 100:.2f} ₽\n\n"
        profile_text += f"🔗 **Ваша реферальная ссылка:**\n"
        profile_text += f"`https://t.me/TSIUL_race_2025_bot?start={user_id}`\n\n"
        profile_text += f"💡 **Приглашайте друзей и получайте 5% с их пополнений!**"
        
        await callback.message.edit_text(
            profile_text,
            reply_markup=get_profile_keyboard(),
            parse_mode="Markdown"
        )
        
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "profile", callback.from_user.id)
        await callback.answer("❌ Ошибка при загрузке профиля", show_alert=True)

@router_profile.callback_query(F.data == "back_to_menu_from_profile")
async def back_to_menu_from_profile(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню из профиля"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "back_to_menu_from_profile")
        
        from logic.ikb import get_main_menu_keyboard
        
        await callback.message.edit_text(
            "🏠 **Главное меню**\n\n"
            "Выберите действие:",
            reply_markup=get_main_menu_keyboard(),
            parse_mode="Markdown"
        )
        
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "back_to_menu_from_profile", callback.from_user.id)
        await callback.answer("❌ Ошибка при возврате в меню", show_alert=True)