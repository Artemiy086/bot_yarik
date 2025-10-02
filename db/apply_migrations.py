#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Скрипт для применения миграций базы данных
"""
import asyncio
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные окружения из корневой папки
project_root = Path(__file__).parent.parent
dotenv_path = project_root / '.env'
load_dotenv(dotenv_path)

# Добавляем корневую папку проекта в sys.path для корректного импорта
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from database import Database
from utils.logger import setup_logger

logger = setup_logger("migrations")

async def apply_migrations():
    """Применяет все миграции из папки migrations"""
    
    # Загружаем переменные окружения
    dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path)
        logger.info("Переменные окружения загружены")
    else:
        logger.error("Файл .env не найден")
        return False
    
    # Проверяем обязательные переменные
    required_vars = ["DB_USER", "DB_PASSWORD", "DB_DATABASE", "DB_HOST", "DB_PORT"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Отсутствуют обязательные переменные окружения: {missing_vars}")
        return False
    
    # Инициализируем базу данных
    db = Database()
    
    try:
        # Создаем пул соединений
        await db.create_pool()
        logger.info("Соединение с базой данных установлено")
        
        # Создаем таблицу для отслеживания миграций, если её нет
        await create_migrations_table(db)
        
        # Получаем список уже примененных миграций
        applied_migrations = await get_applied_migrations(db)
        
        # Находим все файлы миграций
        migrations_dir = Path(__file__).parent / "migrations"
        if not migrations_dir.exists():
            logger.warning("Папка migrations не найдена")
            return True
        
        migration_files = sorted([f for f in migrations_dir.glob("*.sql")])
        
        if not migration_files:
            logger.info("Файлы миграций не найдены")
            return True
        
        logger.info(f"Найдено {len(migration_files)} файлов миграций")
        
        # Применяем каждую миграцию
        for migration_file in migration_files:
            migration_name = migration_file.name
            
            if migration_name in applied_migrations:
                logger.info(f"Миграция {migration_name} уже применена, пропускаем")
                continue
            
            logger.info(f"Применяем миграцию: {migration_name}")
            
            try:
                # Читаем содержимое файла миграции
                with open(migration_file, 'r', encoding='utf-8') as f:
                    migration_sql = f.read()
                
                # Применяем миграцию
                await db._execute_query(migration_sql)
                
                # Отмечаем миграцию как примененную
                await mark_migration_applied(db, migration_name)
                
                logger.info(f"Миграция {migration_name} успешно применена")
                
            except Exception as e:
                logger.error(f"Ошибка при применении миграции {migration_name}: {e}")
                return False
        
        logger.info("Все миграции успешно применены")
        return True
        
    except Exception as e:
        logger.error(f"Ошибка при применении миграций: {e}")
        return False
    
    finally:
        # Закрываем соединение с базой данных
        await db.close_pool()

async def create_migrations_table(db: Database):
    """Создает таблицу для отслеживания миграций"""
    query = """
    CREATE TABLE IF NOT EXISTS migrations (
        id SERIAL PRIMARY KEY,
        migration_name VARCHAR(255) NOT NULL UNIQUE,
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """
    
    try:
        await db._execute_query(query)
        logger.info("Таблица migrations создана/проверена")
    except Exception as e:
        logger.error(f"Ошибка при создании таблицы migrations: {e}")
        raise

async def get_applied_migrations(db: Database) -> list:
    """Получает список уже примененных миграций"""
    try:
        result = await db._fetch_all("SELECT migration_name FROM migrations ORDER BY applied_at")
        return [row['migration_name'] for row in result]
    except Exception as e:
        logger.error(f"Ошибка при получении списка миграций: {e}")
        return []

async def mark_migration_applied(db: Database, migration_name: str):
    """Отмечает миграцию как примененную"""
    query = "INSERT INTO migrations (migration_name) VALUES ($1)"
    await db._execute_query(query, migration_name)

if __name__ == "__main__":
    try:
        success = asyncio.run(apply_migrations())
        if success:
            logger.info("Миграции применены успешно")
            sys.exit(0)
        else:
            logger.error("Ошибка при применении миграций")
            sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Применение миграций прервано пользователем")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)
