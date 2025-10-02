"""
Модуль для пополнения кошелька через ЮКассу
"""
import os
import uuid
import json
from typing import Optional
from aiogram import Bot, types
from aiogram.types import LabeledPrice, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from wallet.wallet_manager import WalletManager
from utils.logger import setup_logger, log_user_action, log_error

logger = setup_logger("wallet_payment")

class WalletPaymentManager:
    """Менеджер пополнения кошелька через ЮКассу"""
    
    def __init__(self):
        self.yookassa_token = os.getenv("YOOKASSA_PROVIDER_TOKEN")
        if not self.yookassa_token:
            logger.error("YOOKASSA_PROVIDER_TOKEN не установлен")
    
    async def create_deposit_invoice(self, bot: Bot, user_id: int, amount_rub: int, 
                                   user_email: str = None, user_phone: str = None) -> Optional[types.Message]:
        """
        Создает invoice для пополнения кошелька
        
        Args:
            bot: Экземпляр бота
            user_id: ID пользователя
            amount_rub: Сумма пополнения в рублях
            user_email: Email пользователя
            user_phone: Телефон пользователя
            
        Returns:
            Сообщение с invoice или None при ошибке
        """
        try:
            if not self.yookassa_token:
                logger.error(f"YOOKASSA_PROVIDER_TOKEN не установлен для пользователя {user_id}")
                return None
            
            if amount_rub < 1:
                logger.error(f"Некорректная сумма пополнения: {amount_rub} для пользователя {user_id}")
                return None
            
            # Создаем уникальный ID для платежа
            payment_id = str(uuid.uuid4())
            amount_kopecks = amount_rub * 100  # Конвертируем в копейки
            
            # Получаем информацию о пользователе
            from main import db
            user = await db.get_user_by_id(user_id)
            if not user:
                logger.error(f"Пользователь {user_id} не найден")
                return None
            
            # Извлекаем email и телефон из first_name если не переданы
            if not user_email or not user_phone:
                from logic.profile import extract_user_data
                _, extracted_email, extracted_phone = extract_user_data(user['first_name'])
                user_email = user_email or extracted_email
                user_phone = user_phone or extracted_phone
            
            # Логируем параметры платежа
            logger.info(f"Создание invoice для пользователя {user_id}: сумма {amount_rub} руб, payment_id: {payment_id}")
            logger.info(f"YooKassa токен: {self.yookassa_token[:10]}...")
            logger.info(f"Email: {user_email}, Phone: {user_phone}")
            
            # Создаем invoice
            invoice_message = await bot.send_invoice(
                chat_id=user_id,
                title="Пополнение кошелька",
                description=f"Пополнение внутреннего кошелька на {amount_rub} руб.",
                payload=f"wallet_deposit_{payment_id}",
                provider_token=self.yookassa_token,
                currency="RUB",
                prices=[LabeledPrice(label="Пополнение кошелька", amount=amount_kopecks)],
                start_parameter="wallet_deposit",
                need_email=False,  # Отключаем обязательный email
                need_phone_number=False,  # Отключаем обязательный телефон
                send_phone_number_to_provider=False,  # Не отправляем телефон провайдеру
                reply_markup=self._get_deposit_keyboard()
            )
            
            # Сохраняем информацию о платеже для последующей обработки
            await self._save_deposit_info(payment_id, user_id, amount_kopecks)
            
            log_user_action(logger, user_id, "deposit_invoice_created", f"Amount: {amount_rub} rub")
            return invoice_message
            
        except Exception as e:
            log_error(logger, e, "create_deposit_invoice", user_id)
            return None
    
    async def _save_deposit_info(self, payment_id: str, user_id: int, amount_kopecks: int):
        """Сохраняет информацию о пополнении для последующей обработки"""
        try:
            # Здесь можно сохранить в Redis или базу данных
            # Пока просто логируем
            logger.info(f"Сохранена информация о пополнении: {payment_id}, пользователь {user_id}, сумма {amount_kopecks}")
        except Exception as e:
            log_error(logger, e, "_save_deposit_info", user_id)
    
    async def process_successful_deposit(self, user_id: int, payment_info: types.SuccessfulPayment, wallet_manager_instance) -> bool:
        """
        Обрабатывает успешное пополнение кошелька
        
        Args:
            user_id: ID пользователя
            payment_info: Информация о платеже
            
        Returns:
            True если пополнение обработано успешно
        """
        try:
            amount_kopecks = payment_info.total_amount
            amount_rub = amount_kopecks / 100
            
            # Пополняем кошелек
            success = await wallet_manager_instance.add_funds(
                user_id=user_id,
                amount=amount_kopecks,
                description=f"Пополнение через ЮКассу на {amount_rub:.2f} руб."
            )
            
            if success:
                # Начисляем реферальную выплату (5% от суммы пополнения)
                await self._process_referral_payment(user_id, amount_kopecks)
                
                log_user_action(logger, user_id, "deposit_successful", f"Amount: {amount_rub} rub")
                return True
            else:
                logger.error(f"Не удалось пополнить кошелек для пользователя {user_id}")
                return False
                
        except Exception as e:
            log_error(logger, e, "process_successful_deposit", user_id)
            return False
    
    async def _process_referral_payment(self, user_id: int, amount_kopecks: int):
        """Обрабатывает реферальную выплату (5% от суммы пополнения)"""
        try:
            from main import db
            
            # Получаем ID пригласившего пользователя
            referrer_id = await db.get_referrer_id(user_id)
            
            if referrer_id:
                # Рассчитываем реферальную выплату (5% от суммы)
                referral_amount = int(amount_kopecks * 0.05)  # 5%
                
                if referral_amount > 0:
                    # Начисляем реферальную выплату на кошелек пригласившего
                    wallet_manager_instance = WalletManager(db)
                    await wallet_manager_instance.add_funds(
                        user_id=referrer_id,
                        amount=referral_amount,
                        description=f"Реферальная выплата 5% от пополнения пользователя {user_id}"
                    )
                    
                    # Записываем в историю реферальных выплат
                    await db.add_referral_payment(
                        referrer_id=referrer_id,
                        referred_id=user_id,
                        amount=referral_amount,
                        payment_type="deposit_referral"
                    )
                    
                    log_user_action(logger, referrer_id, "referral_payment_received", 
                                  f"Amount: {referral_amount/100:.2f} rub from user {user_id}")
                    
        except Exception as e:
            log_error(logger, e, "_process_referral_payment", user_id)
    
    def _get_deposit_keyboard(self) -> InlineKeyboardMarkup:
        """Создает клавиатуру для пополнения кошелька"""
        builder = InlineKeyboardBuilder()
        builder.row(types.InlineKeyboardButton(text="Оплатить", pay=True))
        builder.row(types.InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_deposit"))
        return builder.as_markup()
    
    def get_deposit_amounts_keyboard(self) -> InlineKeyboardMarkup:
        """Создает клавиатуру с суммами для пополнения"""
        builder = InlineKeyboardBuilder()
        
        # Популярные суммы
        amounts = [100, 500, 1000, 2000, 5000, 10000]
        
        # Первый ряд: 100, 500, 1000
        builder.row(
            types.InlineKeyboardButton(text="100 ₽", callback_data="deposit_100"),
            types.InlineKeyboardButton(text="500 ₽", callback_data="deposit_500"),
            types.InlineKeyboardButton(text="1000 ₽", callback_data="deposit_1000")
        )
        
        # Второй ряд: 2000, 5000, 10000
        builder.row(
            types.InlineKeyboardButton(text="2000 ₽", callback_data="deposit_2000"),
            types.InlineKeyboardButton(text="5000 ₽", callback_data="deposit_5000"),
            types.InlineKeyboardButton(text="10000 ₽", callback_data="deposit_10000")
        )
        
        # Кнопка для ввода своей суммы
        builder.row(types.InlineKeyboardButton(text="💳 Ввести свою сумму", callback_data="deposit_custom"))
        
        # Кнопка возврата
        builder.row(types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_menu_from_order"))
        
        return builder.as_markup()
    
    def get_custom_deposit_keyboard(self) -> InlineKeyboardMarkup:
        """Создает клавиатуру для ввода своей суммы пополнения"""
        builder = InlineKeyboardBuilder()
        builder.row(types.InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_deposit"))
        return builder.as_markup()

# Глобальный экземпляр менеджера платежей
wallet_payment_manager = WalletPaymentManager()
