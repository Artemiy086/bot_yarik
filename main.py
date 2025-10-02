import logging
from aiogram import Bot, Dispatcher
import asyncio
import os
from dotenv import load_dotenv
from aiogram.fsm.state import StatesGroup, State
from aiogram import types
from utils.logger import setup_logger, log_error
from utils.error_handler import init_error_handler

# Настройка логгера
logger = setup_logger("bot_main")

# RegistrationStates удалены - регистрация больше не нужна


class AdminStates(StatesGroup):
    WAITING_SUPPLIERS_FILE = State()


dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
    logger.info("Успешно загружены переменные окружения")
else:
    logger.warning("Файл .env не найден")

# Проверка обязательных переменных окружения
required_env_vars = ["BOT_TOKEN", "DB_USER", "DB_PASSWORD", "DB_DATABASE", "DB_HOST", "DB_PORT"]
missing_vars = [var for var in required_env_vars if not os.getenv(var)]

if missing_vars:
    logger.error(f"Отсутствуют обязательные переменные окружения: {missing_vars}")
    raise ValueError(f"Отсутствуют обязательные переменные окружения: {missing_vars}")

# Проверка необязательных переменных окружения
if not os.getenv("GROUP_ID"):
    logger.warning("GROUP_ID не установлен - заявки не будут отправляться в группу")

bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()
from db import Database
db = Database()


async def setup_commands(bot: Bot):
    try:
        commands = [
            types.BotCommand(command="/start", description="Старт бота"),
        ]
        await bot.set_my_commands(commands)
        logger.info("Команды бота установлены")
    except Exception as e:
        log_error(logger, e, "setup_commands")
        raise

async def on_startup(bot: Bot):
    try:
        await setup_commands(bot)
        # Инициализируем обработчик ошибок
        init_error_handler(bot)
        logger.info("Бот запущен")
        
        # Отправка уведомления о запуске бота
        try:
            await bot.send_message(
                chat_id=5159492829,
                text="🚀 Бот запущен в polling режиме!\n\n"
                     f"Время запуска: {os.popen('date').read().strip()}"
            )
            logger.info("Уведомление о запуске отправлено")
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления о запуске: {e}")
    except Exception as e:
        log_error(logger, e, "on_startup")
        raise

async def on_shutdown(bot: Bot):
    """Обработчик завершения работы бота"""
    try:
        logger.info("Завершение работы бота...")
        await db.close_pool()
        logger.info("Бот остановлен")
    except Exception as e:
        log_error(logger, e, "on_shutdown")

async def main():    
    try:
        from logic.start import router
        from logic.profile import router_profile
        from logic.admin import admin_router
        from logic.menu import menu_router
        from wallet.wallet_interface import wallet_router
        from wallet.wallet_purchases import wallet_purchases_router
        
        logger.info("Инициализация базы данных...")
        await db.create_pool()
        
        # Проверка соединения с БД
        if await db.health_check():
            logger.info("Соединение с базой данных установлено")
        else:
            logger.error("Не удалось установить соединение с базой данных")
            raise RuntimeError("Ошибка соединения с базой данных")
        
        # Инициализируем менеджер кошелька
        from wallet.wallet_manager import init_wallet_manager
        init_wallet_manager(db)
        logger.info("Менеджер кошелька инициализирован")
        
        dp.include_routers(
            router, 
            router_profile, 
            admin_router,
            menu_router,
            wallet_router,
            wallet_purchases_router
        )
        
        # Регистрируем обработчик успешных платежей для пополнения кошелька
        from wallet.wallet_payment import wallet_payment_manager
        
        dp.startup.register(on_startup)
        dp.shutdown.register(on_shutdown)
        
        logger.info("Запуск бота...")
        await dp.start_polling(bot)
    except Exception as ex:
        log_error(logger, ex, "main")
        raise


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        log_error(logger, e, "main_loop")
        raise

