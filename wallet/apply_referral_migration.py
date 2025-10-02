#!/usr/bin/env python3
"""
Скрипт для применения миграции реферальной системы
"""
import os

from dotenv import load_dotenv
dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path)

import asyncio
import asyncpg
import sys
import os

# Добавляем корневую папку в путь
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logger import setup_logger

logger = setup_logger("referral_migration")

async def apply_referral_migration():
    """Применяет миграцию реферальной системы"""
    try:
        # Читаем конфигурацию базы данных из main.py
        from main import DATABASE_URL
        
        # Подключаемся к базе данных
        conn = await asyncpg.connect(DATABASE_URL)
        
        logger.info("Начинаем применение миграции реферальной системы...")
        
        # Читаем и выполняем миграцию
        with open('db/migrations/003-add-referral-system.sql', 'r', encoding='utf-8') as f:
            migration_sql = f.read()
        
        await conn.execute(migration_sql)
        
        logger.info("✅ Миграция реферальной системы успешно применена!")
        
        # Проверяем, что колонки добавлены
        result = await conn.fetch("""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = 'users' 
            AND column_name IN ('referred_by', 'referral_earnings')
        """)
        
        logger.info("Добавленные колонки:")
        for row in result:
            logger.info(f"  - {row['column_name']}: {row['data_type']} (nullable: {row['is_nullable']})")
        
        # Проверяем таблицу реферальных выплат
        tables = await conn.fetch("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_name = 'referral_payments'
        """)
        
        if tables:
            logger.info("✅ Таблица referral_payments создана")
        else:
            logger.warning("⚠️ Таблица referral_payments не найдена")
        
        await conn.close()
        logger.info("Миграция завершена успешно!")
        
    except Exception as e:
        logger.error(f"Ошибка при применении миграции: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(apply_referral_migration())
