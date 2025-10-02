from datetime import date
import asyncpg
from asyncpg import Pool, Record
from typing import Optional, List, Dict, Any
import os
from utils.logger import setup_logger, log_error, log_database_operation

logger = setup_logger("database")

DB_CONFIG = {
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_DATABASE"),
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT")),
}


class Database:
    def __init__(self):
        self.pool: Optional[Pool] = None
        self._initialized = False

    async def create_pool(self):
        """Создание пула соединений (вызывается один раз при запуске)"""
        if self._initialized:
            logger.debug("Пул соединений уже инициализирован")
            return
            
        try:
            self.pool = await asyncpg.create_pool(**DB_CONFIG)
            self._initialized = True
            logger.info("Пул соединений с базой данных создан")
        except Exception as e:
            log_error(logger, e, "create_pool")
            raise

    async def _get_connection(self):
        """Получение соединения из пула"""
        if not self.pool:
            await self.create_pool()
        return self.pool.acquire()

    async def _execute_query(self, query: str, *args):
        """Выполнение запроса с автоматическим управлением соединением"""
        async with await self._get_connection() as conn:
            return await conn.execute(query, *args)

    async def _fetch_row(self, query: str, *args):
        """Получение одной строки с автоматическим управлением соединением"""
        async with await self._get_connection() as conn:
            return await conn.fetchrow(query, *args)

    async def _fetch_all(self, query: str, *args):
        """Получение всех строк с автоматическим управлением соединением"""
        async with await self._get_connection() as conn:
            return await conn.fetch(query, *args)

    # ===== USER METHODS =====
    async def add_user(self, user_data: Dict[str, Any]) -> None:
        try:
            query = """
            INSERT INTO users (
                id, first_name, status, referrals_count, referred_by, wallet, referral_earnings
            ) VALUES ($1, $2, $3, $4, $5, $6, $7)
            ON CONFLICT (id) DO UPDATE SET
                first_name = EXCLUDED.first_name
            """
            
            await self._execute_query(query, 
                user_data['id'],
                user_data['first_name'],
                0,     # status - по умолчанию 0
                0,     # referrals_count - по умолчанию 0
                user_data.get('referred_by'),  # referred_by
                0,     # wallet - по умолчанию 0
                0      # referral_earnings - по умолчанию 0
            )
            
            log_database_operation(logger, "INSERT/UPDATE", "users", f"User ID: {user_data['id']}")
            
        except Exception as e:
            log_error(logger, e, "add_user", user_data.get('id'))
            raise

    async def get_user_by_id(self, user_id: int) -> Optional[Record]:
        try:
            result = await self._fetch_row(
                "SELECT * FROM users WHERE id = $1", 
                user_id
            )
            
            if result:
                log_database_operation(logger, "SELECT", "users", f"User ID: {user_id}")
            else:
                logger.debug(f"Пользователь с ID {user_id} не найден")
            
            return result
            
        except Exception as e:
            log_error(logger, e, "get_user_by_id", user_id)
            raise

    async def get_all_users(self) -> List[Record]:
        try:
            result = await self._fetch_all("SELECT * FROM users")
            
            log_database_operation(logger, "SELECT", "users", f"Retrieved {len(result)} users")
            return result
            
        except Exception as e:
            log_error(logger, e, "get_all_users")
            raise

    async def close_pool(self):
        """Закрытие пула соединений"""
        if self.pool:
            await self.pool.close()
            self._initialized = False
            logger.info("Пул соединений с базой данных закрыт")

    async def health_check(self) -> bool:
        """Проверка здоровья соединения с БД"""
        try:
            await self._fetch_row("SELECT 1")
            return True
        except Exception as e:
            log_error(logger, e, "health_check")
            return False

    # ===== REFERRAL METHODS =====
    async def increment_referrals(self, user_id: int) -> None:
        """Увеличивает счетчик рефералов пользователя на 1"""
        try:
            query = """
            UPDATE users 
            SET referrals_count = referrals_count + 1 
            WHERE id = $1
            """
            
            await self._execute_query(query, user_id)
            log_database_operation(logger, "UPDATE", "users", f"Incremented referrals for User ID: {user_id}")
            
        except Exception as e:
            log_error(logger, e, "increment_referrals", user_id)
            raise

    async def get_user_referrals_count(self, user_id: int) -> int:
        """Получает количество рефералов пользователя"""
        try:
            result = await self._fetch_row(
                "SELECT referrals_count FROM users WHERE id = $1", 
                user_id
            )
            
            if result:
                count = result['referrals_count']
                log_database_operation(logger, "SELECT", "users", f"Referrals count for User ID: {user_id}: {count}")
                return count
            else:
                logger.warning(f"Пользователь с ID {user_id} не найден при получении количества рефералов")
                return 0
                
        except Exception as e:
            log_error(logger, e, "get_user_referrals_count", user_id)
            raise
    
    # ===== REFERRAL METHODS =====
    async def increment_referrals_count(self, user_id: int) -> None:
        """Увеличивает счетчик рефералов пользователя"""
        try:
            query = "UPDATE users SET referrals_count = referrals_count + 1 WHERE id = $1"
            await self._execute_query(query, user_id)
            log_database_operation(logger, "UPDATE", "users", f"Incremented referrals count for User ID: {user_id}")
        except Exception as e:
            log_error(logger, e, "increment_referrals_count", user_id)
            raise
    
    async def get_referrer_id(self, user_id: int) -> Optional[int]:
        """Получает ID пригласившего пользователя"""
        try:
            result = await self._fetch_row(
                "SELECT referred_by FROM users WHERE id = $1", 
                user_id
            )
            
            if result and result['referred_by']:
                return result['referred_by']
            return None
                
        except Exception as e:
            log_error(logger, e, "get_referrer_id", user_id)
            raise
    
    async def add_referral_payment(self, referrer_id: int, referred_id: int, amount: int, payment_type: str) -> None:
        """Добавляет запись о реферальной выплате"""
        try:
            query = """
            INSERT INTO referral_payments (referrer_id, referred_id, amount, payment_type)
            VALUES ($1, $2, $3, $4)
            """
            
            await self._execute_query(query, referrer_id, referred_id, amount, payment_type)
            
            # Обновляем общую сумму реферальных выплат
            await self._execute_query(
                "UPDATE users SET referral_earnings = referral_earnings + $1 WHERE id = $2",
                amount, referrer_id
            )
            
            log_database_operation(logger, "INSERT", "referral_payments", 
                                 f"Referral payment: {amount} from {referred_id} to {referrer_id}")
            
        except Exception as e:
            log_error(logger, e, "add_referral_payment", referrer_id)
            raise
    
    async def get_referral_earnings(self, user_id: int) -> int:
        """Получает общую сумму реферальных выплат пользователя"""
        try:
            result = await self._fetch_row(
                "SELECT referral_earnings FROM users WHERE id = $1", 
                user_id
            )
            
            if result:
                return result['referral_earnings'] or 0
            return 0
                
        except Exception as e:
            log_error(logger, e, "get_referral_earnings", user_id)
            raise
    

