"""
Модуль для покупок через внутренний кошелек
"""
import os
import json
from aiogram import types, Router, F, Bot
from aiogram.fsm.context import FSMContext
from wallet.wallet_manager import WalletManager
from utils.logger import setup_logger, log_user_action, log_error
from logic.ikb import get_back_to_menu_keyboard, get_main_menu_keyboard
from main import db

logger = setup_logger("wallet_purchases")

wallet_purchases_router = Router()

@wallet_purchases_router.callback_query(F.data == "buy_database_wallet")
async def handle_buy_database_wallet(callback: types.CallbackQuery, state: FSMContext):
    """Обработка покупки базы поставщиков через кошелек"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "database_purchase_wallet_started")
        
        # Цена базы поставщиков (в копейках)
        DATABASE_PRICE = 3000 * 100  # 3000 рублей
        
        # Проверяем баланс пользователя
        wallet_manager_instance = WalletManager(db)
        balance = await wallet_manager_instance.get_wallet_balance(user_id)
        balance_rub = balance / 100
        
        if balance < DATABASE_PRICE:
            shortage = DATABASE_PRICE - balance
            shortage_rub = shortage / 100
            
            await callback.message.edit_text(
                f"❌ **Недостаточно средств на кошельке** 💸\n\n"
                f"💰 **Текущий баланс:** {balance_rub:.2f} ₽\n"
                f"💳 **Стоимость базы:** 3000.00 ₽\n"
                f"💸 **Не хватает:** {shortage_rub:.2f} ₽\n\n"
                f"💡 **Пополните кошелек** для покупки базы поставщиков: 🛒",
                reply_markup=get_database_insufficient_funds_keyboard(),
                parse_mode="Markdown"
            )
            await callback.answer("❌ Недостаточно средств")
            return
        
        # Сохраняем тип покупки в состоянии
        await state.update_data(purchase_type="database")
        
        # Показываем подтверждение списания средств
        await callback.message.edit_text(
            f"Подтверждаем списание 3000 рублей?",
            reply_markup=get_payment_confirmation_keyboard(),
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "handle_buy_database_wallet", callback.from_user.id)
        await callback.answer("❌ Ошибка при оформлении покупки", show_alert=True)

@wallet_purchases_router.callback_query(F.data == "confirm_database_purchase")
async def confirm_database_purchase(callback: types.CallbackQuery):
    """Подтверждение покупки базы поставщиков"""
    try:
        user_id = callback.from_user.id
        DATABASE_PRICE = 3000 * 100  # 3000 рублей в копейках
        
        # Списываем средства с кошелька
        wallet_manager_instance = WalletManager(db)
        success = await wallet_manager_instance.deduct_funds(
            user_id=user_id,
            amount=DATABASE_PRICE,
            description="Покупка базы поставщиков"
        )
        
        if success:
            # Отправляем ссылки на базу поставщиков
            await callback.message.edit_text(
                "✅ **ПОКУПКА УСПЕШНО ЗАВЕРШЕНА!** 🎉\n\n"
                "📦 **База поставщиков:**\n\n"
                "1) https://t.me/+m7JMhAywQJBmMGRi\n"
                "2) https://t.me/+DRqN8RVVEDtjZWIy\n"
                "3) https://t.me/addlist/2PVIrj-93482MDdi\n"
                "4) https://t.me/+qQnxnQVxr845ZmYy\n"
                "5) @Drop_CAPS_751\n\n"
                "💡 **Сохраните ссылки!** Они будут доступны в вашем кошельке. 💾",
                reply_markup=get_back_to_menu_keyboard(),
                parse_mode="Markdown"
            )
            
            log_user_action(logger, user_id, "database_purchased_wallet", f"Amount: {DATABASE_PRICE}")
            await callback.answer("✅ База поставщиков куплена!")
        else:
            await callback.message.edit_text(
                "❌ **ОШИБКА ПРИ ПОКУПКЕ**\n\n"
                "Не удалось списать средства с кошелька.\n"
                "Попробуйте еще раз или обратитесь в поддержку.",
                reply_markup=get_back_to_menu_keyboard(),
                parse_mode="Markdown"
            )
            await callback.answer("❌ Ошибка при покупке", show_alert=True)
        
    except Exception as e:
        log_error(logger, e, "confirm_database_purchase", callback.from_user.id)
        await callback.answer("❌ Ошибка при покупке", show_alert=True)

@wallet_purchases_router.callback_query(F.data == "order_pf_wallet")
async def handle_order_pf_wallet(callback: types.CallbackQuery, state: FSMContext):
    """Обработка заказа ПФ через кошелек"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "pf_order_wallet_started")
        
        # Получаем данные заказа из состояния
        data = await state.get_data()
        links = data.get("links", "")
        days = data.get("days", 0)
        pf_count_num = data.get("pf_count_num", 0)
        cost = data.get("cost", 0)
        
        if not all([links, days, pf_count_num, cost]):
            await callback.answer("❌ Данные заказа не найдены", show_alert=True)
            return
        
        # Проверяем баланс пользователя
        wallet_manager_instance = WalletManager(db)
        balance = await wallet_manager_instance.get_wallet_balance(user_id)
        balance_rub = balance / 100
        cost_rub = cost / 100
        
        if balance < cost:
            shortage = cost - balance
            shortage_rub = shortage / 100
            
            await callback.message.edit_text(
                f"❌ **Недостаточно средств на кошельке**\n\n"
                f"💰 **Текущий баланс:** {balance_rub:.2f} ₽\n"
                f"💳 **Стоимость заказа:** {cost_rub:.2f} ₽\n"
                f"💸 **Не хватает:** {shortage_rub:.2f} ₽\n\n"
                f"💡 **Пополните кошелек** для оформления заказа:",
                reply_markup=get_pf_insufficient_funds_keyboard(),
                parse_mode="Markdown"
            )
            await callback.answer("❌ Недостаточно средств")
            return
        
        # Сохраняем тип покупки в состоянии
        await state.update_data(purchase_type="pf")
        
        # Показываем подтверждение списания средств
        await callback.message.edit_text(
            f"Подтверждаем списание {cost_rub:.0f} рублей?",
            reply_markup=get_payment_confirmation_keyboard(),
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "handle_order_pf_wallet", callback.from_user.id)
        await callback.answer("❌ Ошибка при оформлении заказа", show_alert=True)

@wallet_purchases_router.callback_query(F.data == "confirm_pf_order")
async def confirm_pf_order(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    """Подтверждение заказа ПФ"""
    try:
        user_id = callback.from_user.id
        
        # Получаем данные заказа
        data = await state.get_data()
        links = data.get("links", "")
        days = data.get("days", 0)
        pf_count_num = data.get("pf_count_num", 0)
        cost = data.get("cost", 0)
        
        if not all([links, days, pf_count_num, cost]):
            await callback.answer("❌ Данные заказа не найдены", show_alert=True)
            return
        
        # Списываем средства с кошелька
        success = await wallet_manager_instance.deduct_funds(
            user_id=user_id,
            amount=cost,
            description=f"Заказ ПФ: {pf_count_num} ПФ на {days} дней"
        )
        
        if success:
            # Отправляем заявку в группу администраторов
            group_id = os.getenv("GROUP_ID")
            if group_id:
                try:
                    # Получаем данные пользователя из базы данных
                    user = await db.get_user_by_id(user_id)
                    
                    # Формируем информацию о пользователе
                    user_info = f"👤 **Пользователь:** {callback.from_user.first_name}"
                    if callback.from_user.last_name:
                        user_info += f" {callback.from_user.last_name}"
                    user_info += f"\n🆔 **ID:** {user_id}"
                    if callback.from_user.username:
                        user_info += f"\n📱 **Username:** @{callback.from_user.username}"
                    
                    # Добавляем данные из базы данных
                    if user and user['first_name']:
                        user_info += f"\n📝 **Имя:** {user['first_name']}"
                    
                    # Экранируем специальные символы в links
                    escaped_links = links.replace('_', '\\_').replace('*', '\\*').replace('[', '\\[').replace(']', '\\]').replace('(', '\\(').replace(')', '\\)')
                    
                    # Формируем сообщение для группы
                    group_message = (
                        "🆕 **НОВЫЙ ОПЛАЧЕННЫЙ ЗАКАЗ ПФ (КОШЕЛЕК)**\n\n"
                        f"{user_info}\n\n"
                        f"📅 **Период:** {days} дней\n"
                        f"📊 **Количество ПФ:** {pf_count_num}\n"
                        f"🔗 **Ссылки:** {escaped_links}\n"
                        f"💰 **Сумма оплаты:** {cost / 100:.2f} руб. (списано с кошелька)"
                    )
                    
                    # Отправляем сообщение в группу
                    await bot.send_message(
                        chat_id=group_id,
                        text=group_message,
                        parse_mode="Markdown"
                    )
                    
                    log_user_action(logger, user_id, "pf_order_sent_to_group_wallet", f"Group ID: {group_id}")
                    
                except Exception as e:
                    log_error(logger, e, "send_pf_order_to_group_wallet", user_id)
                    logger.error(f"Ошибка отправки заказа ПФ в группу {group_id}: {e}")
            
            # Уведомляем пользователя
            await callback.message.edit_text(
                "✅ **ЗАКАЗ УСПЕШНО ОФОРМЛЕН!**\n\n"
                f"📅 **Период:** {days} дней\n"
                f"📊 **Количество ПФ:** {pf_count_num}\n"
                f"🔗 **Ссылки:** {links}\n"
                f"💰 **Сумма:** {cost / 100:.2f} ₽ (списано с кошелька)\n\n"
                "Мы свяжемся с вами в ближайшее время для уточнения деталей.",
                reply_markup=get_back_to_menu_keyboard(),
                parse_mode="Markdown"
            )
            
            # Очищаем состояние
            await state.clear()
            
            log_user_action(logger, user_id, "pf_order_completed_wallet", f"Days: {days}, PF Count: {pf_count_num}, Cost: {cost}")
            await callback.answer("✅ Заказ оформлен!")
        else:
            await callback.message.edit_text(
                "❌ **ОШИБКА ПРИ ОФОРМЛЕНИИ ЗАКАЗА**\n\n"
                "Не удалось списать средства с кошелька.\n"
                "Попробуйте еще раз или обратитесь в поддержку.",
                reply_markup=get_back_to_menu_keyboard(),
                parse_mode="Markdown"
            )
            await callback.answer("❌ Ошибка при оформлении заказа", show_alert=True)
        
    except Exception as e:
        log_error(logger, e, "confirm_pf_order", callback.from_user.id)
        await callback.answer("❌ Ошибка при оформлении заказа", show_alert=True)

# Клавиатуры для различных состояний
def get_database_insufficient_funds_keyboard() -> types.InlineKeyboardMarkup:
    """Клавиатура при недостатке средств для покупки базы"""
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="💳 Пополнить кошелек", callback_data="deposit_wallet"))
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
    return builder.as_markup()

def get_database_confirmation_keyboard() -> types.InlineKeyboardMarkup:
    """Клавиатура подтверждения покупки базы"""
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="✅ Купить", callback_data="confirm_database_purchase"))
    builder.row(types.InlineKeyboardButton(text="❌ Отмена", callback_data="back_to_menu_from_order"))
    return builder.as_markup()

def get_payment_confirmation_keyboard() -> types.InlineKeyboardMarkup:
    """Клавиатура подтверждения списания средств"""
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="✅ Да", callback_data="confirm_payment"))
    builder.row(types.InlineKeyboardButton(text="❌ Нет", callback_data="cancel_payment"))
    return builder.as_markup()

def get_pf_insufficient_funds_keyboard() -> types.InlineKeyboardMarkup:
    """Клавиатура при недостатке средств для заказа ПФ"""
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="💳 Пополнить кошелек", callback_data="deposit_wallet"))
    builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
    return builder.as_markup()

def get_pf_confirmation_keyboard() -> types.InlineKeyboardMarkup:
    """Клавиатура подтверждения заказа ПФ"""
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="✅ Заказать", callback_data="confirm_pf_order"))
    builder.row(types.InlineKeyboardButton(text="❌ Отмена", callback_data="back_to_menu_from_order"))
    return builder.as_markup()

@wallet_purchases_router.callback_query(F.data == "confirm_payment")
async def handle_confirm_payment(callback: types.CallbackQuery, state: FSMContext):
    """Обработка подтверждения платежа"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "payment_confirmed")
        
        # Получаем данные из состояния
        data = await state.get_data()
        purchase_type = data.get("purchase_type")
        
        if purchase_type == "database":
            # Перенаправляем на подтверждение покупки базы
            await confirm_database_purchase(callback)
        elif purchase_type == "pf":
            # Перенаправляем на подтверждение заказа ПФ
            await confirm_pf_order(callback, state, callback.bot)
        else:
            await callback.answer("❌ Неизвестный тип покупки", show_alert=True)
            
    except Exception as e:
        log_error(logger, e, "handle_confirm_payment", callback.from_user.id)
        await callback.answer("❌ Ошибка при подтверждении", show_alert=True)

@wallet_purchases_router.callback_query(F.data == "cancel_payment")
async def handle_cancel_payment(callback: types.CallbackQuery, state: FSMContext):
    """Обработка отмены платежа"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "payment_cancelled")
        
        # Очищаем состояние
        await state.clear()
        
        await callback.message.edit_text(
            "❌ **Платеж отменен**\n\n"
            "Вы можете вернуться в главное меню и попробовать снова.",
            reply_markup=get_back_to_menu_keyboard(),
            parse_mode="Markdown"
        )
        await callback.answer("Платеж отменен")
        
    except Exception as e:
        log_error(logger, e, "handle_cancel_payment", callback.from_user.id)
        await callback.answer("❌ Ошибка при отмене", show_alert=True)
