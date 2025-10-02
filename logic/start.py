from aiogram.filters.command import Command
from aiogram import types, Router
from main import db
from aiogram.fsm.context import FSMContext
from utils.logger import setup_logger, log_user_action, log_error
from utils.error_handler import handle_errors
from logic.ikb import get_main_menu_keyboard

logger = setup_logger("start_module")

router = Router()

@router.message(Command("start"))
@handle_errors("start_command")
async def start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    log_user_action(logger, user_id, "start_command")
    
    # Проверяем, есть ли реферальный код в команде
    referral_id = None
    if len(message.text.split()) > 1:
        try:
            referral_id = int(message.text.split()[1])
            log_user_action(logger, user_id, f"referral_code_used: {referral_id}")
        except ValueError:
            log_user_action(logger, user_id, "invalid_referral_code")
    
    # Проверяем, существует ли пользователь
    user = await db.get_user_by_id(user_id)
    
    if user is None:
        # Новый пользователь - регистрируем с рефералом
        user_data = {
            'id': user_id,
            'first_name': message.from_user.first_name or "Пользователь",
            'referred_by': referral_id if referral_id and referral_id != user_id else None
        }
        
        await db.add_user(user_data)
        log_user_action(logger, user_id, "user_auto_registered")
        
        # Если есть реферал, уведомляем его
        if referral_id and referral_id != user_id:
            try:
                referrer = await db.get_user_by_id(referral_id)
                if referrer:
                    # Увеличиваем счетчик рефералов
                    await db.increment_referrals_count(referral_id)
                    log_user_action(logger, referral_id, f"new_referral: {user_id}")
            except Exception as e:
                log_error(logger, e, "referral_notification", user_id)
    else:
        # Существующий пользователь
        log_user_action(logger, user_id, "already_registered")
    
    # Показываем главное меню
    if referral_id and referral_id != user_id:
        welcome_text = "🎉 **Добро пожаловать по реферальной ссылке!**\n\nВыберите вариант:"
        await message.answer(
            welcome_text,
            reply_markup=get_main_menu_keyboard(),
            parse_mode="Markdown"
        )
    else:
        await message.answer(
            "Выберите вариант:",
            reply_markup=get_main_menu_keyboard()
        )