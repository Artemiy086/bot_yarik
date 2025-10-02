from aiogram import Bot, Dispatcher, Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.types import LabeledPrice
from utils.validation import validate_price, validate_service, validate_cancel_command
from utils.logger import setup_logger, log_user_action, log_error, log_payment, log_file_operation
from utils.invoice_manager import invoice_manager
from main import db
from utils.error_handler import handle_errors
from logic.ikb import (
    get_main_menu_keyboard,
    get_payment_keyboard,
    get_period_selection_keyboard,
    get_pf_count_selection_keyboard,
    get_links_input_keyboard,
    get_back_to_menu_keyboard
)

def calculate_pf_cost(pf_count: int, days: int, links_count: int) -> int:
    """Расчет стоимости ПФ по фиксированным ценам (в копейках)"""
    # Цены за 1 ссылку в зависимости от количества ПФ и дней
    prices = {
        (15, 1): 100,   # 15 ПФ 1 день = 100 руб
        (15, 3): 270,   # 15 ПФ 3 дня = 270 руб
        (15, 7): 600,   # 15 ПФ 7 дней = 600 руб
        (30, 1): 180,   # 30 ПФ 1 день = 180 руб
        (30, 3): 460,   # 30 ПФ 3 дня = 460 руб
        (30, 7): 1000,  # 30 ПФ 7 дней = 1000 руб
        (50, 1): 280,   # 50 ПФ 1 день = 280 руб
        (50, 3): 670,   # 50 ПФ 3 дня = 670 руб
        (50, 7): 1450,  # 50 ПФ 7 дней = 1450 руб
    }
    
    # Получаем цену за 1 ссылку
    price_per_link = prices.get((pf_count, days), 0)
    
    if price_per_link == 0:
        # Если комбинация не найдена, используем старую формулу как fallback
        return 5 * days * pf_count * links_count * 100
    
    # Возвращаем стоимость в копейках
    return price_per_link * links_count * 100
import uuid
import os
import json

def extract_user_data(first_name: str) -> tuple:
    """
    Извлекает имя, email и телефон из поля first_name
    Формат: имя$$%%email$$%%phone
    """
    if '$$%%' in first_name:
        parts = first_name.split('$$%%')
        if len(parts) == 3:
            return parts[0], parts[1], parts[2]
        elif len(parts) == 2:
            return parts[0], parts[1], None
        else:
            return first_name, None, None
    else:
        return first_name, None, None

logger = setup_logger("menu_module")

menu_router = Router()

# Обработчик ИИ-менеджера
@menu_router.callback_query(F.data == "avito_ii")
async def handle_ai_manager(callback: types.CallbackQuery):
    try:
        user_id = callback.from_user.id
        logger.info(f"AI Manager clicked by user {user_id}, callback_data: {callback.data}")
        log_user_action(logger, user_id, "ai_manager_clicked")
        
        await callback.message.edit_text(
            "🤖 обратитесь к админу @sergin_official",
            reply_markup=get_back_to_menu_keyboard()
        )
        await callback.answer("✅ Сообщение отправлено")
        
    except Exception as e:
        logger.error(f"Error in handle_ai_manager: {e}")
        log_error(logger, e, "handle_ai_manager", callback.from_user.id)
        await callback.answer("❌ Произошла ошибка", show_alert=True)

YOOKASSA_PROVIDER_TOKEN = os.getenv("YOOKASSA_PROVIDER_TOKEN")
DATABASE_PRICE = 3000 * 100

if not YOOKASSA_PROVIDER_TOKEN:
    logger.error("YOOKASSA_PROVIDER_TOKEN не установлен")

class OrderStates(StatesGroup):
    WAITING_LINKS = State()

class PaymentStates(StatesGroup):
    WAITING_PAYMENT = State()

# Команда /menu удалена - теперь используется только /start

@menu_router.callback_query(F.data == "buy_database")
async def handle_buy_database(callback: types.CallbackQuery, state: FSMContext, bot: Bot):
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "database_purchase_started")
        
        # Отправляем информационное сообщение о базе поставщиков
        database_info = (
            "💲**База поставщиков для работы по ДРОПу и ОПТу**\n\n"
            "**Ниша:** одежда и кроссовки\n"
            "**Цена:** 3000 рублей\n"
            "**Количество поставщиков:** более 30\n\n"
            "• Через 3-4 продажи вы окупите полностью эту базу поставщиков.\n"
            "• Большинство поставщиков проверены лично мной и моей команды.\n"
            "• Я думаю, что каждый опытный дропер был бы рад такой базе на старте, ведь вы сэкономите свое время.\n\n"
            "При покупке скину в ЛС своих любимых поставщиков)\n\n"
            "Можете задать любой вопрос по базе: @sergin\\_official"
        )
        
        # Создаем клавиатуру с кнопками покупки через кошелек и возврата в меню
        builder = InlineKeyboardBuilder()
        builder.row(types.InlineKeyboardButton(text="💳 Купить через кошелек", callback_data="buy_database_wallet"))
        builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
        
        await callback.message.edit_text(
            database_info,
            reply_markup=builder.as_markup(),
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "handle_buy_database", callback.from_user.id)
        await callback.answer("Произошла ошибка. Попробуйте позже.", show_alert=True)

# Старый обработчик покупки базы через прямые платежи удален - теперь используется система кошелька

# Старый обработчик pre_checkout удален - теперь используется система кошелька


# Старый обработчик отмены invoice удален - теперь используется система кошелька

# Старый обработчик успешных платежей удален - теперь используется система кошелька

# Старый обработчик отмены платежей удален - теперь используется система кошелька

@menu_router.callback_query(F.data == "order_pf")
async def handle_order_pf(callback: types.CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "pf_order_started")
        
        # Показываем выбор периода без состояния
        await callback.message.edit_text(
            "📅 **Выберите период работы:**\n\n"
            "❗️Если выбираете более 1 дня, то каждая накрутка идет с утра, кроме первой она в ближайшее время накрутки\n\n"
            "Укажите, на какой срок крутить ПФ:",
            reply_markup=get_period_selection_keyboard(),
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "handle_order_pf", callback.from_user.id)
        await callback.answer("Произошла ошибка. Попробуйте позже.", show_alert=True)

# Обработчики выбора периода
@menu_router.callback_query(F.data.startswith("period_"))
async def handle_period_selection(callback: types.CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        period_type = callback.data.split("_")[1]
        
        # Обрабатываем только фиксированные варианты
        # Сохраняем выбранный период и переходим к выбору количества ПФ
        period_map = {
            "1": "1 день",
            "3": "3 дня", 
            "7": "7 дней"
        }
        period_text = period_map.get(period_type, period_type)
        
        await state.update_data(period=period_text)
        
        await callback.message.edit_text(
            f"📊 **Выберите количество ПФ:**\n\n"
            f"Рекомендация: Если объявление новое, то крутить 30 и более ПФ (зависит от ниши)\n\n"
            f"Период: **{period_text}**\n"
            f"Укажите, сколько ПФ накрутить:",
            reply_markup=get_pf_count_selection_keyboard(),
            parse_mode="Markdown"
        )
        
        await callback.answer()
        log_user_action(logger, user_id, "period_selected", f"Period: {period_type}")
        
    except Exception as e:
        log_error(logger, e, "handle_period_selection", callback.from_user.id)
        await callback.answer("Произошла ошибка. Попробуйте позже.", show_alert=True)

# Обработчик для кастомных периодов удален - используются только фиксированные варианты


# Обработчики выбора количества ПФ
@menu_router.callback_query(F.data.startswith("pf_"))
async def handle_pf_count_selection(callback: types.CallbackQuery, state: FSMContext):
    try:
        user_id = callback.from_user.id
        pf_count = callback.data.split("_")[1]
        
        # Обрабатываем только фиксированные варианты
        await state.update_data(pf_count=pf_count)
        await state.set_state(OrderStates.WAITING_LINKS)
        
        data = await state.get_data()
        period = data.get('period', 'Не указан')
        
        await callback.message.edit_text(
            f"🔗 **Отправьте ссылку:**\n\n"
            f"Период: **{period}**\n"
            f"Количество ПФ: **{pf_count}**\n\n"
            f"Отправьте ссылку на товар/услугу, для которого нужны ПФ.\n"
            f"⚠️ **В одном заказе можно указать только одну ссылку.**",
            reply_markup=get_links_input_keyboard(),
            parse_mode="Markdown"
        )
        
        await callback.answer()
        log_user_action(logger, user_id, "pf_count_selected", f"PF Count: {pf_count}")
        
    except Exception as e:
        log_error(logger, e, "handle_pf_count_selection", callback.from_user.id)
        await callback.answer("Произошла ошибка. Попробуйте позже.", show_alert=True)

# Обработчик для кастомных ПФ удален - используются только фиксированные варианты

@menu_router.message(OrderStates.WAITING_LINKS)
async def process_links(message: types.Message, state: FSMContext, bot: Bot):
    try:
        user_id = message.from_user.id
        
        if validate_cancel_command(message.text):
            await state.clear()
            await message.answer("Действие отменено")
            log_user_action(logger, user_id, "order_cancelled", "links_step")
            return
            
        links = message.text.strip()
        if not links:
            await message.reply(
                "❌ **Ошибка!** Пожалуйста, отправьте ссылки на товары/услуги.\n\n"
                "Попробуйте еще раз или вернитесь в меню:",
                reply_markup=get_back_to_menu_keyboard(),
                parse_mode="Markdown"
            )
            return
        
        data = await state.get_data()
        period = data.get('period', 'Не указан')
        pf_count = data.get('pf_count', 'Не указано')
        
        # Вычисляем стоимость по фиксированным ценам
        try:
            # Извлекаем количество дней из периода
            if "дней" in period:
                days = int(period.split()[0])
            elif period == "1 день":
                days = 1
            elif period == "3 дня":
                days = 3
            elif period == "7 дней":
                days = 7
            else:
                days = 1  # По умолчанию
            
            # Извлекаем количество ПФ
            pf_count_num = int(pf_count)
            
            # Проверяем, что есть ровно одна ссылка
            links_count = links.count('https://')
            
            if links_count == 0:
                await message.reply(
                    "❌ **Ошибка!** Не найдено ни одной ссылки.\n\n"
                    "Пожалуйста, убедитесь, что вы отправили ссылку в формате https://...",
                    reply_markup=get_back_to_menu_keyboard(),
                    parse_mode="Markdown"
                )
                return
            
            if links_count > 1:
                await message.reply(
                    "❌ **Ошибка!** В одном заказе можно указать только одну ссылку.\n\n"
                    "Пожалуйста, отправьте только одну ссылку на товар/услугу:",
                    reply_markup=get_back_to_menu_keyboard(),
                    parse_mode="Markdown"
                )
                return
            
            # Вычисляем стоимость по фиксированным ценам (в копейках для YooKassa)
            cost = calculate_pf_cost(pf_count_num, days, links_count)
            
            # Проверяем, что стоимость положительна и больше 60 рублей
            if cost <= 0:
                await message.reply(
                    "❌ **Ошибка!** Некорректная стоимость заказа.\n\n"
                    f"Расчет: 5 × {days} × {pf_count_num} × {links_count} = {cost // 100} руб.\n"
                    "Пожалуйста, проверьте введенные данные.",
                    reply_markup=get_back_to_menu_keyboard(),
                    parse_mode="Markdown"
                )
                return
            
            if cost < 6000:  # Минимум 60 рублей (6000 копеек)
                await message.reply(
                    "❌ **Ошибка!** Минимальная сумма заказа составляет 60 рублей.\n\n"
                    f"Текущая стоимость: {cost // 100} руб.\n"
                    "Пожалуйста, увеличьте количество ПФ или период накрутки.",
                    reply_markup=get_back_to_menu_keyboard(),
                    parse_mode="Markdown"
                )
                return
            
            # Сохраняем данные при оформлении  в состоянии
            await state.update_data(
                links=links,
                cost=cost,
                days=days,
                pf_count_num=pf_count_num
            )
            
            # Формируем сообщение с информацией о заказе и стоимости
            order_summary = (
                "📋 **Сводка заказа:**\n\n"
                f"📅 **Период:** {period} ({days} дней)\n"
                f"📊 **Количество ПФ:** {pf_count_num}\n"
                f"🔗 **Ссылка:** {links}\n\n"
                f"💰 **Стоимость:** {cost // 100} руб.\n"
                f"📝 **Расчет:** {cost // 100} руб.\n\n"
                "Для продолжения необходимо произвести оплату:"
            )
            
            # Переходим к оплате через кошелек
            await state.update_data(
                cost=cost,
                days=days,
                pf_count_num=pf_count_num,
                links=links
            )
            
            # Показываем кнопку оплаты через кошелек
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.row(types.InlineKeyboardButton(text="💳 Оплатить через кошелек", callback_data="order_pf_wallet"))
            builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
            
            await message.answer(
                f"💳 **ОПЛАТА ЧЕРЕЗ КОШЕЛЕК**\n\n"
                f"📋 **Сводка заказа:**\n\n"
                f"📅 **Период:** {period} ({days} дней)\n"
                f"📊 **Количество ПФ:** {pf_count_num}\n"
                f"🔗 **Ссылка:** {links}\n\n"
                f"💰 **Стоимость:** {cost // 100} руб.\n"
                f"📝 **Расчет:** {cost // 100} руб.\n\n"
                f"💡 **Оплата будет списана с вашего внутреннего кошелька**",
                reply_markup=builder.as_markup(),
                parse_mode="Markdown"
            )
            
            log_user_action(logger, user_id, "pf_payment_requested", f"Cost: {cost}, Days: {days}, PF: {pf_count_num}")
            
        except (ValueError, TypeError) as e:
            log_error(logger, e, "cost_calculation", user_id)
            await message.answer(
                "❌ **Ошибка расчета стоимости!** Пожалуйста, попробуйте оформить заказ заново.",
                reply_markup=get_back_to_menu_keyboard(),
                parse_mode="Markdown"
            )
            await state.clear()
        
    except Exception as e:
        log_error(logger, e, "process_links", message.from_user.id)
        
        # Проверяем, является ли ошибка связанной с некорректной суммой
        if "CURRENCY_TOTAL_AMOUNT_INVALID" in str(e) or "total price must be positive" in str(e):
            await message.answer(
                "❌ **Ошибка!** Некорректная сумма заказа.\n\n"
                "Пожалуйста, проверьте введенные данные и попробуйте снова.",
                reply_markup=get_back_to_menu_keyboard(),
                parse_mode="Markdown"
            )
        else:
            await message.answer("Произошла ошибка при оформлении заказа.")

# Универсальный обработчик возврата в главное меню
@menu_router.callback_query(F.data == "back_to_menu_from_order")
async def back_to_menu_from_order(callback: types.CallbackQuery, state: FSMContext):
    """В меню"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "back_to_main_menu")
        
        # Очищаем состояние заказа
        await state.clear()
        
        await callback.message.edit_text(
            "🏠 Главное меню",
            reply_markup=get_main_menu_keyboard(),
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "back_to_main_menu", callback.from_user.id)
        await callback.answer("❌ Произошла ошибка", show_alert=True)


# Обработчик кнопки "Моя рефка"
@menu_router.callback_query(F.data == "my_referral")
async def handle_my_referral(callback: types.CallbackQuery):
    """Обработчик кнопки 'Моя рефка' - показывает реферальную ссылку"""
    try:
        user_id = callback.from_user.id
        log_user_action(logger, user_id, "referral_link_requested")
        
        # Получаем количество рефералов пользователя
        referrals_count = await db.get_user_referrals_count(user_id)
        
        # Формируем реферальную ссылку
        referral_link = f"https://t.me/TSIUL_race_2025_bot?start={user_id}"
        builder = InlineKeyboardBuilder()
        builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))

        # Формируем сообщение
        message_text = (
            "🔗 **Ваша реферальная ссылка**\n\n"
            f"**Ссылка:** `{referral_link}`\n\n"
            f"👥 **Привлечено рефералов:** {referrals_count}\n\n"
            "📋 **Как это работает:**\n"
            "• Отправьте эту ссылку друзьям\n"
            "• Когда они перейдут по ссылке и зарегистрируются\n"
            "• Ваш счетчик рефералов увеличится\n"
            "• Вы получите бонусы за каждого привлеченного пользователя"
        )
        
        await callback.message.answer(message_text, parse_mode="Markdown", reply_markup=builder.as_markup())
        await callback.answer()
        
    except Exception as e:
        log_error(logger, e, "handle_my_referral", callback.from_user.id)
        await callback.answer("Произошла ошибка при получении реферальной ссылки.", show_alert=True)

# Хэндлеры для остальных кнопок (заглушки)




