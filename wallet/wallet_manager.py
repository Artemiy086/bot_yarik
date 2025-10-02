"""
Менеджер внутреннего кошелька пользователей
"""
import asyncio
from typing import Optional, Dict, List, Tuple
from datetime import datetime, timezone
from db.database import Database
from utils.logger import setup_logger, log_error, log_user_action

logger = setup_logger("wallet_manager")

class WalletManager:
    """Класс для управления внутренним кошельком пользователей"""
    
    def __init__(self, db: Database):
        self.db = db
    
    async def get_wallet_balance(self, user_id: int) -> int:
        """
        Получает баланс кошелька пользователя в копейках
        
        Args:
            user_id: ID пользователя
            
        Returns:
            Баланс в копейках (0 если пользователь не найден)
        """
        try:
            query = """
                SELECT wallet FROM users 
                WHERE id = $1
            """
            result = await self.db._fetch_row(query, user_id)
            
            if result:
                return result['wallet']
            else:
                # Пользователь не найден
                return 0
                
        except Exception as e:
            log_error(logger, e, "get_wallet_balance", user_id)
            return 0
    
    async def create_wallet(self, user_id: int) -> bool:
        """
        Инициализирует кошелек для пользователя (устанавливает wallet = 0 если не установлен)
        
        Args:
            user_id: ID пользователя
            
        Returns:
            True если кошелек инициализирован успешно
        """
        try:
            # Обновляем wallet на 0 если он NULL (для старых пользователей)
            query = """
                UPDATE users 
                SET wallet = 0 
                WHERE id = $1 AND wallet IS NULL
            """
            await self.db._execute_query(query, user_id)
            log_user_action(logger, user_id, "wallet_initialized")
            return True
            
        except Exception as e:
            log_error(logger, e, "create_wallet", user_id)
            return False
    
    async def add_funds(self, user_id: int, amount: int, description: str = "Пополнение кошелька") -> bool:
        """
        Пополняет кошелек пользователя
        
        Args:
            user_id: ID пользователя
            amount: Сумма в копейках (должна быть положительной)
            description: Описание транзакции
            
        Returns:
            True если пополнение прошло успешно
        """
        if amount <= 0:
            logger.error(f"Попытка пополнения с некорректной суммой: {amount} для пользователя {user_id}")
            return False
        
        try:
            # Инициализируем кошелек если нужно
            await self.create_wallet(user_id)
            
            # Обновляем баланс
            query = """
                UPDATE users 
                SET wallet = wallet + $2
                WHERE id = $1
            """
            await self.db._execute_query(query, user_id, amount)
            
            log_user_action(logger, user_id, "wallet_deposit", f"Amount: {amount}")
            return True
            
        except Exception as e:
            log_error(logger, e, "add_funds", user_id)
            return False
    
    async def deduct_funds(self, user_id: int, amount: int, description: str, 
                          product_type: str = None, product_data: Dict = None) -> bool:
        """
        Списывает средства с кошелька пользователя
        
        Args:
            user_id: ID пользователя
            amount: Сумма в копейках (должна быть положительной)
            description: Описание транзакции
            product_type: Тип продукта
            product_data: Дополнительные данные о продукте
            
        Returns:
            True если списание прошло успешно
        """
        if amount <= 0:
            logger.error(f"Попытка списания с некорректной суммой: {amount} для пользователя {user_id}")
            return False
        
        try:
            # Проверяем достаточность средств
            current_balance = await self.get_wallet_balance(user_id)
            if current_balance < amount:
                logger.warning(f"Недостаточно средств для списания: {current_balance} < {amount} для пользователя {user_id}")
                return False
            
            # Списываем средства
            query = """
                UPDATE users 
                SET wallet = wallet - $2
                WHERE id = $1 AND wallet >= $2
            """
            result = await self.db._execute_query(query, user_id, amount)
            
            if result == "UPDATE 0":
                logger.warning(f"Не удалось списать средства для пользователя {user_id}")
                return False
            
            log_user_action(logger, user_id, "wallet_deduction", f"Amount: {amount}, Product: {product_type}")
            return True
            
        except Exception as e:
            log_error(logger, e, "deduct_funds", user_id)
            return False
    
    async def get_wallet_info(self, user_id: int) -> Dict:
        """
        Получает полную информацию о кошельке пользователя
        
        Args:
            user_id: ID пользователя
            
        Returns:
            Словарь с информацией о кошельке
        """
        try:
            balance = await self.get_wallet_balance(user_id)
            
            return {
                'balance': balance,
                'balance_rub': balance / 100,  # Баланс в рублях
                'recent_transactions': []  # История транзакций больше не ведется
            }
            
        except Exception as e:
            log_error(logger, e, "get_wallet_info", user_id)
            return {
                'balance': 0,
                'balance_rub': 0.0,
                'recent_transactions': []
            }
    
    async def can_afford(self, user_id: int, amount: int) -> bool:
        """
        Проверяет, может ли пользователь позволить себе покупку
        
        Args:
            user_id: ID пользователя
            amount: Сумма в копейках
            
        Returns:
            True если средств достаточно
        """
        balance = await self.get_wallet_balance(user_id)
        return balance >= amount

# Глобальный экземпляр менеджера кошелька
wallet_manager = None

def init_wallet_manager(db: Database):
    """Инициализирует глобальный менеджер кошелька"""
    global wallet_manager
    wallet_manager = WalletManager(db)
    return wallet_manager
