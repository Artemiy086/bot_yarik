"""
Интерфейс для работы с кошельком пользователя
"""
from aiogram import types, Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from wallet.wallet_manager import WalletManager
from wallet.wallet_payment import wallet_payment_manager
from utils.logger import setup_logger, log_user_action, log_error
from logic.ikb import get_back_to_menu_keyboard
from main import db

logger = setup_logger("wallet_interface")

# Состояния для пополнения кошелька
class WalletStates(StatesGroup):
    WAITING_CUSTOM_AMOUNT = State()

wallet_router = Router()

@wallet_router.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: types.PreCheckoutQuery):
    """Обрабатывает pre_checkout_query для платежей пополнения кошелька"""
    try:
        user_id = pre_checkout_query.from_user.id
        logger.info(f"Получен pre_checkout_query от пользователя {user_id}: {pre_checkout_query.invoice_payload}")
        
        # Проверяем, что это платеж пополнения кошелька
        if pre_checkout_query.invoice_payload.startswith("wallet_deposit"):
            # Подтверждаем платеж
            await pre_checkout_query.answer(ok=True)
            logger.info(f"Pre-checkout подтвержден для пользователя {user_id}")
        else:
            # Отклоняем платеж
            await pre_checkout_query.answer(ok=False, error_message="Неизвестный тип платежа")
            logger.warning(f"Отклонен pre-checkout для пользователя {user_id}: неизвестный payload")
            
    except Exception as e:
        log_error(logger, e, "process_pre_checkout_query", pre_checkout_query.from_user.id)
        await pre_checkout_query.answer(ok=False, error_message="Ошибка обработки платежа")

@wallet_router.message(F.content_type == "successful_payment")
async def process_wallet_deposit_payment(message: types.Message):
    """Обрабатывает успешные платежи пополнения кошелька"""
    try:
        user_id = message.from_user.id
        payment_info = message.successful_payment
        
        # Проверяем, что это платеж пополнения кошелька
        if payment_info.invoice_payload.startswith("wallet_deposit"):
            wallet_manager_instance = WalletManager(db)
            success = await wallet_payment_manager.process_successful_deposit(user_id, payment_info, wallet_manager_instance)
            
            if success:
                amount_rub = payment_info.total_amount / 100
                await message.answer(
                    f"✅ **КОШЕЛЕК ПОПОЛНЕН!** 🎉\n\n"
                    f"💰 **Сумма пополнения:** {amount_rub:.2f} ₽\n"
                    f"💳 **Способ оплаты:** ЮКасса\n\n"
                    f"🛒 Теперь вы можете совершать покупки в боте!",
                    reply_markup=get_back_to_menu_keyboard(),
                    parse_mode="Markdown"
                )
                log_user_action(logger, user_id, "wallet_deposit_successful", f"Amount: {amount_rub}")
            else:
                await message.answer(
                    "❌ **ОШИБКА ПРИ ПОПОЛНЕНИИ**\n\n"
                    "Не удалось пополнить кошелек. Обратитесь в поддержку.",
                    reply_markup=get_back_to_menu_keyboard(),
                    parse_mode="Markdown"
                )
        
    except Exception as e:
        log_error(logger, e, "process_wallet_deposit_payment", message.from_user.id)
        await message.answer("❌ Произошла ошибка при пополнении кошелька")

@wallet_router.callback_query(F.data == "wallet")
async def show_wallet(callback: types.CallbackQuery):
    """Показывает информацию о кошельке пользователя"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "wallet_viewed")
        
        # Получаем информацию о кошельке
        wallet_manager_instance = WalletManager(db)
        wallet_info = await wallet_manager_instance.get_wallet_info(user_id)
        
        # Формируем сообщение
        balance_rub = wallet_info['balance_rub']
        
        message_text = f"""
💰 **ВАШ КОШЕЛЕК**

💳 **Текущий баланс:** {balance_rub:.2f} ₽

💡 **Пополните кошелек для покупок в боте** 🛒
"""
        
        # Создаем клавиатуру
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.row(types.InlineKeyboardButton(text="💳 Пополнить", callback_data="deposit_wallet"))
        builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
        
        await callback.message.edit_text(
            message_text,
            reply_markup=builder.as_markup(),
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "show_wallet", callback.from_user.id)
        await callback.answer("❌ Ошибка загрузки кошелька", show_alert=True)

@wallet_router.callback_query(F.data == "deposit_wallet")
async def start_deposit(callback: types.CallbackQuery):
    """Начинает процесс пополнения кошелька"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "deposit_started")
        
        message_text = """
💳 **ПОПОЛНЕНИЕ КОШЕЛЬКА**

Выберите сумму для пополнения или введите свою:

💰 **Популярные суммы:**
• 100 ₽ - минимальное пополнение 🏁
• 500 ₽ - для небольших покупок 🛍️
• 1000 ₽ - оптимальный выбор ⭐
• 2000 ₽ - для крупных заказов 📦
• 5000 ₽ - максимальная экономия 💰
• 10000 ₽ - для постоянных клиентов 👑

💡 **Преимущества внутреннего кошелька:**
• Быстрые покупки без повторной оплаты ⚡
• История всех операций 📊
• Безопасное хранение средств 🔒
• Мгновенные транзакции 🚀
"""
        
        await callback.message.edit_text(
            message_text,
            reply_markup=wallet_payment_manager.get_deposit_amounts_keyboard(),
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "start_deposit", callback.from_user.id)
        await callback.answer("❌ Ошибка при пополнении", show_alert=True)

@wallet_router.callback_query(F.data == "cancel_deposit")
async def cancel_deposit(callback: types.CallbackQuery, state: FSMContext):
    """Отменяет пополнение кошелька"""
    try:
        user_id = callback.from_user.id
        await state.clear()
        
        await callback.message.edit_text(
            "❌ **Пополнение отменено**\n\n"
            "Вы можете пополнить кошелек позже через меню.",
            reply_markup=get_back_to_menu_keyboard(),
            parse_mode="Markdown"
        )
        
        log_user_action(logger, user_id, "deposit_cancelled")
        await callback.answer("Пополнение отменено")
        
    except Exception as e:
        log_error(logger, e, "cancel_deposit", callback.from_user.id)
        await callback.answer("❌ Ошибка при отмене", show_alert=True)

@wallet_router.callback_query(F.data.startswith("deposit_"))
async def handle_deposit_amount(callback: types.CallbackQuery, bot: Bot):
    """Обрабатывает выбор суммы для пополнения"""
    try:
        user_id = callback.from_user.id
        amount_text = callback.data.replace("deposit_", "")
        
        if amount_text == "custom":
            # Переходим к вводу своей суммы
            await callback.message.edit_text(
                "💳 **Введите сумму пополнения**\n\n"
                "Напишите сумму в рублях (например: 1500, 2500, 10000):\n\n"
                "💡 Минимальная сумма: 100 ₽\n"
                "💡 Максимальная сумма: 100000 ₽",
                reply_markup=wallet_payment_manager.get_custom_deposit_keyboard(),
                parse_mode="Markdown"
            )
            await callback.answer()
            return
        
        try:
            amount_rub = int(amount_text)
        except ValueError:
            await callback.answer("❌ Некорректная сумма", show_alert=True)
            return
        
        if amount_rub < 100:
            await callback.answer("❌ Минимальная сумма: 100 ₽", show_alert=True)
            return
        
        if amount_rub > 100000:
            await callback.answer("❌ Максимальная сумма: 100000 ₽", show_alert=True)
            return
        
        # Создаем invoice для пополнения
        invoice_message = await wallet_payment_manager.create_deposit_invoice(
            bot=bot,
            user_id=user_id,
            amount_rub=amount_rub
        )
        
        if invoice_message:
            await callback.answer("✅ Счет для пополнения создан")
        else:
            await callback.answer("❌ Ошибка создания счета", show_alert=True)
        
    except Exception as e:
        log_error(logger, e, "handle_deposit_amount", callback.from_user.id)
        await callback.answer("❌ Ошибка при создании счета", show_alert=True)

@wallet_router.message(WalletStates.WAITING_CUSTOM_AMOUNT)
async def process_custom_amount(message: types.Message, state: FSMContext, bot: Bot):
    """Обрабатывает ввод пользовательской суммы"""
    try:
        user_id = message.from_user.id
        
        # Проверяем на отмену
        if message.text.lower() in ['отмена', 'cancel', 'назад']:
            await state.clear()
            await message.answer("❌ Пополнение отменено")
            return
        
        try:
            amount_rub = int(message.text.strip())
        except ValueError:
            await message.reply(
                "❌ **Ошибка!** Введите корректную сумму в рублях.\n\n"
                "Примеры: 1500, 2500, 10000\n\n"
                "Попробуйте еще раз или нажмите 'Отмена':",
                reply_markup=wallet_payment_manager.get_custom_deposit_keyboard(),
                parse_mode="Markdown"
            )
            return
        
        if amount_rub < 100:
            await message.reply(
                "❌ **Ошибка!** Минимальная сумма пополнения: 100 ₽\n\n"
                "Попробуйте еще раз:",
                reply_markup=wallet_payment_manager.get_custom_deposit_keyboard(),
                parse_mode="Markdown"
            )
            return
        
        if amount_rub > 100000:
            await message.reply(
                "❌ **Ошибка!** Максимальная сумма пополнения: 100000 ₽\n\n"
                "Попробуйте еще раз:",
                reply_markup=wallet_payment_manager.get_custom_deposit_keyboard(),
                parse_mode="Markdown"
            )
            return
        
        # Создаем invoice
        invoice_message = await wallet_payment_manager.create_deposit_invoice(
            bot=bot,
            user_id=user_id,
            amount_rub=amount_rub
        )
        
        if invoice_message:
            await message.answer("✅ Счет для пополнения создан")
            await state.clear()
        else:
            await message.answer("❌ Ошибка создания счета")
        
    except Exception as e:
        log_error(logger, e, "process_custom_amount", message.from_user.id)
        await message.answer("❌ Произошла ошибка при создании счета")

# Обработчик истории транзакций удален - история больше не ведется

@wallet_router.callback_query(F.data == "cancel_deposit")
async def cancel_deposit(callback: types.CallbackQuery, state: FSMContext):
    """Отменяет пополнение кошелька"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "deposit_cancelled")
        
        await state.clear()
        await callback.message.edit_text(
            "❌ **Пополнение отменено**\n\n"
            "Вы можете пополнить кошелек в любое время через главное меню.",
            reply_markup=get_back_to_menu_keyboard(),
            parse_mode="Markdown"
        )
        await callback.answer("❌ Пополнение отменено")
        
    except Exception as e:
        log_error(logger, e, "cancel_deposit", callback.from_user.id)
        await callback.answer("❌ Ошибка при отмене", show_alert=True)
