import logging
import ssl
import os
import asyncio
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from dotenv import load_dotenv
from webhook.webhook_config import WebhookConfig
from utils.logger import setup_logger, log_error

# Загрузка переменных окружения из .env файла
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
    print(f"Переменные окружения загружены из {dotenv_path}")
else:
    print(f"Файл .env не найден по пути {dotenv_path}")

# Настройка логгера
logger = setup_logger("webhook_server_simple")

# Валидация конфигурации
try:
    WebhookConfig.validate()
    logger.info("Конфигурация webhook валидна")
except ValueError as e:
    logger.error(f"Ошибка конфигурации: {e}")
    raise

# Инициализация бота и диспетчера
bot = Bot(token=WebhookConfig.BOT_TOKEN)
dp = Dispatcher()

async def setup_commands():
    """Установка команд бота"""
    try:
        from aiogram import types
        commands = [
            types.BotCommand(command="/start", description="Старт бота"),
            types.BotCommand(command="/help", description="Помощь и инструкции"),
            types.BotCommand(command="/menu", description="Доступные услуги"),
        ]
        await bot.set_my_commands(commands)
        logger.info("Команды бота установлены")
    except Exception as e:
        log_error(logger, e, "setup_commands")
        raise

async def on_startup():
    """Обработчик запуска"""
    try:
        from db import Database
        db = Database()
        
        logger.info("Инициализация базы данных...")
        await db.create_pool()
        
        # Проверка соединения с БД
        if await db.health_check():
            logger.info("Соединение с базой данных установлено")
        else:
            logger.error("Не удалось установить соединение с базой данных")
            raise RuntimeError("Ошибка соединения с базой данных")
        
        await setup_commands()
        
        logger.info("Бот запущен в webhook режиме")
        
        # Отправка уведомления о запуске бота
        try:
            await bot.send_message(
                chat_id=5159492829,
                text="🚀 Бот запущен в webhook режиме!\n\n"
                     f"Время запуска: {os.popen('date').read().strip()}"
            )
            logger.info("Уведомление о запуске отправлено")
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления о запуске: {e}")
    except Exception as e:
        log_error(logger, e, "on_startup")
        raise

async def on_shutdown():
    """Обработчик завершения работы бота"""
    try:
        logger.info("Завершение работы бота...")
        
        # Удаление webhook
        await bot.delete_webhook()
        logger.info("Webhook удален")
        
        # Закрытие соединения с БД
        from db import Database
        db = Database()
        await db.close_pool()
        
        logger.info("Бот остановлен")
    except Exception as e:
        log_error(logger, e, "on_shutdown")

async def setup_webhook_and_app():
    """Настройка webhook и приложения"""
    # Импорт роутеров
    from logic.start import router
    from logic.profile import router_profile
    from logic.admin import admin_router
    from logic.menu import menu_router
    from wallet.wallet_interface import wallet_router
    from wallet.wallet_purchases import wallet_purchases_router
    
    # Инициализируем менеджер кошелька
    from wallet.wallet_manager import init_wallet_manager
    from db import Database
    db_instance = Database()
    init_wallet_manager(db_instance)
    logger.info("Менеджер кошелька инициализирован")
    
    # Подключение роутеров
    dp.include_routers(
        router, 
        router_profile, 
        admin_router,
        menu_router,
        wallet_router,
        wallet_purchases_router
    )
    
    # Регистрация обработчиков
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    # Установка webhook
    webhook_url = WebhookConfig.get_webhook_url()
    await bot.set_webhook(
        url=webhook_url,
        drop_pending_updates=WebhookConfig.DROP_PENDING_UPDATES,
        secret_token=WebhookConfig.SECRET_TOKEN if WebhookConfig.SECRET_TOKEN else None,
    )
    logger.info(f"Webhook установлен на {webhook_url}")
    
    # Отправка уведомления об установке webhook
    try:
        await bot.send_message(
            chat_id=5159492829,
            text="🔗 Webhook установлен!\n\n"
                 f"URL: {webhook_url}\n"
                 f"Время: {os.popen('date').read().strip()}"
        )
        logger.info("Уведомление об установке webhook отправлено")
    except Exception as e:
        logger.error(f"Ошибка отправки уведомления об установке webhook: {e}")
    
    # Создание aiohttp приложения
    app = web.Application()
    
    # Настройка webhook
    setup_application(app, dp, path=WebhookConfig.WEBHOOK_PATH)
    
    return app

async def main():
    """Основная функция запуска webhook сервера"""
    try:
        # Настройка SSL (если сертификаты предоставлены)
        ssl_context = None
        if WebhookConfig.has_ssl_certificates():
            try:
                ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
                ssl_config = WebhookConfig.get_ssl_context_config()
                ssl_context.load_cert_chain(
                    ssl_config["cert_file"], 
                    ssl_config["key_file"]
                )
                logger.info("SSL сертификаты загружены")
            except Exception as e:
                logger.error(f"Ошибка загрузки SSL сертификатов: {e}")
                ssl_context = None
        
        # Запуск сервера
        logger.info(f"Запуск webhook сервера на {WebhookConfig.WEBHOOK_HOST}:{WebhookConfig.WEBHOOK_PORT}")
        
        # Создаем приложение
        app = await setup_webhook_and_app()
        
        # Запускаем сервер асинхронно
        runner = web.AppRunner(app)
        await runner.setup()
        
        site = web.TCPSite(
            runner, 
            host=WebhookConfig.WEBHOOK_HOST, 
            port=WebhookConfig.WEBHOOK_PORT,
            ssl_context=ssl_context
        )
        await site.start()
        
        logger.info("Webhook сервер запущен")
        
        # Ждем до завершения
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Получен сигнал остановки")
        finally:
            await runner.cleanup()
            logger.info("Webhook сервер остановлен")
            
    except Exception as ex:
        log_error(logger, ex, "main")
        raise

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Webhook сервер остановлен пользователем")
    except Exception as e:
        log_error(logger, e, "webhook_main_loop")
        raise
